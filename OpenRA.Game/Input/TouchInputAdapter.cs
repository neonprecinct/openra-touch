using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using OpenRA.Widgets;

namespace OpenRA
{
	public class TouchInputAdapter
	{
		const int SwipeMoveThreshold = 15;

		enum GestureMode
		{
			None,
			Undecided,
			SingleFingerPanning,
			BoxSelecting,
			TwoFingerGesture,
			DirectUIInteraction
		}

		public static TouchInputAdapter Instance { get; } = new();

		/// <summary>True on Android, or on desktop when OPENRA_TOUCH_EMULATION=1 (left mouse acts as a finger; used for testing).</summary>
		public static bool Active { get; } = OperatingSystem.IsAndroid() || Environment.GetEnvironmentVariable("OPENRA_TOUCH_EMULATION") == "1";

		readonly Func<int2, bool> isUIInteraction;

		public TouchInputAdapter(Func<int2, bool> isUIInteraction = null)
		{
			this.isUIInteraction = isUIInteraction ?? IsUIInteraction;
		}

		static bool IsUIInteraction(int2 pos)
		{
			if (Ui.CurrentWindow() != null)
				return true;

			if (Game.OrderManager?.World == null || Game.OrderManager.World.Type != WorldType.Regular)
				return true;

			var menuRoot = Ui.Root?.GetOrNull("MENU_ROOT");
			if (menuRoot != null)
			{
				foreach (var child in menuRoot.Children)
					if (child.IsVisible())
						return true;
			}

			return IsOverInteractiveWidget(Ui.Root, pos);
		}

		static bool IsOverInteractiveWidget(Widget w, int2 pos)
		{
			if (w == null || !w.IsVisible())
				return false;

			if (w.Id is "INTERACTION_CONTROLLER" or "WORLD_KEYHANDLER" or "GLOBAL_KEYHANDLER" or "PERF_ROOT"
				or "TOOLTIP_CONTAINER" or "MOUSE_ATTATCHMENT" or "CHAT_OVERLAY")
				return false;

			var typeName = w.GetType().Name;
			if (typeName is "WorldInteractionControllerWidget" or "ViewportControllerWidget")
				return false;

			for (var i = w.Children.Count - 1; i >= 0; i--)
				if (IsOverInteractiveWidget(w.Children[i], pos))
					return true;

			if (typeName == "ProductionPaletteWidget")
				return w.EventBoundsContains(pos);

			if (!w.EventBounds.Contains(pos))
				return false;

			if (w is InputWidget inputWidget && inputWidget.IsDisabled())
				return false;

			if (typeName.Contains("Button") ||
				typeName.Contains("Checkbox") ||
				typeName.Contains("Palette") ||
				typeName.Contains("SupportPowers") ||
				typeName.Contains("Radar") ||
				typeName.Contains("Slider") ||
				typeName.Contains("ScrollPanel") ||
				typeName.Contains("ScrollItem") ||
				typeName.Contains("TextField") ||
				typeName.Contains("Tabs"))
				return true;

			if (w.Id is "SIDEBAR_BACKGROUND_TOP" or "SIDEBAR_PRODUCTION" or "SIDEBAR_MONEYBIN")
				return true;

			return false;
		}

		// Fat-finger help: small icon buttons (production tabs, sidebar top buttons) accept taps that land a few pixels outside them.
		const int SnapRadius = 10;
		const int SmallButtonMaxSize = 34;
		int2 snapOffset;

		static Widget FindSmallButtonNear(Widget w, int2 pos)
		{
			if (w == null || !w.IsVisible())
				return null;

			for (var i = w.Children.Count - 1; i >= 0; i--)
			{
				var found = FindSmallButtonNear(w.Children[i], pos);
				if (found != null)
					return found;
			}

			var b = w.EventBounds;
			if (w.GetType().Name.Contains("Button") && b.Width > 0 && b.Width <= SmallButtonMaxSize && b.Height <= SmallButtonMaxSize
				&& !(w is InputWidget iw && iw.IsDisabled()))
			{
				var inflated = new OpenRA.Primitives.Rectangle(b.X - SnapRadius, b.Y - SnapRadius, b.Width + 2 * SnapRadius, b.Height + 2 * SnapRadius);
				if (inflated.Contains(pos))
					return w;
			}

			return null;
		}

		int2 Snap(int2 pos)
		{
			if (Ui.Root == null || IsOverInteractiveWidget(Ui.Root, pos))
				return pos;

			var near = FindSmallButtonNear(Ui.Root, pos);
			if (near == null)
				return pos;

			var b = near.EventBounds;
			return new int2(b.X + b.Width / 2, b.Y + b.Height / 2);
		}

		public bool HasActiveFinger(long fingerId) => firstFingerId == fingerId || secondFingerId == fingerId;

		public int LongPressThresholdMs => Game.Settings?.Game?.TouchHoldDuration ?? 1000;

		// OpenRA Touch: no long-press gestures. One-finger drag box-selects (or pans when OneFingerPan is on).
		public bool IsHolding => false;

		/// <summary>Sticky "add to selection" toggle from the touch command bar (acts as a held Shift).</summary>
		public bool StickyShift { get; set; }

		/// <summary>When on, a one-finger drag on the battlefield pans the camera instead of drawing a selection box.</summary>
		public bool OneFingerPan { get; set; }

		Modifiers WorldModifiers => StickyShift ? Modifiers.Shift : Modifiers.None;

		const int DoubleTapMs = 350;
		const int DoubleTapDistance = 40;
		long lastTapTime = -10000;
		int2 lastTapPos;

		public float HoldProgress
		{
			get
			{
				if (!IsHolding)
					return 0f;

				var elapsed = stopwatch.ElapsedMilliseconds - firstFingerDownTime;
				var threshold = LongPressThresholdMs;
				if (threshold <= 0)
					return 1f;

				return Math.Clamp((float)elapsed / threshold, 0f, 1f);
			}
		}

		public int2 HoldPosition { get; private set; }
		public int2 HoldCurrentPosition { get; private set; }

		readonly ConcurrentQueue<MouseInput> queue = new();
		readonly Stopwatch stopwatch = Stopwatch.StartNew();

		long? firstFingerId;
		int2 previousSinglePanPos;
		long firstFingerDownTime;
		GestureMode gestureMode = GestureMode.None;

		long? secondFingerId;
		int2 secondFingerPos;
		float previousPinchDistance;
		int2 previousPanCenter;

		public void PumpInputs(IInputHandler inputHandler)
		{
			while (queue.TryDequeue(out var input))
				inputHandler.OnMouseInput(input);
		}

		void EnqueueActiveGestureUp()
		{
			if (gestureMode == GestureMode.BoxSelecting || gestureMode == GestureMode.DirectUIInteraction)
				queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Left, HoldCurrentPosition, int2.Zero, Modifiers.None, 0));
			else if (gestureMode == GestureMode.SingleFingerPanning)
				queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Middle, previousSinglePanPos, int2.Zero, Modifiers.None, 0));
			else if (gestureMode == GestureMode.TwoFingerGesture)
				queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Middle, previousPanCenter, int2.Zero, Modifiers.None, 0));
		}

		public void Reset()
		{
			EnqueueActiveGestureUp();
			gestureMode = GestureMode.None;
			firstFingerId = null;
			secondFingerId = null;
		}

		public void OnFingerDown(long fingerId, int2 pos)
		{
			if (gestureMode == GestureMode.None)
			{
				firstFingerId = null;
				secondFingerId = null;
			}
			else if (firstFingerId == fingerId)
			{
				// Missed FINGERUP (e.g. system gesture / focus change): end the previous gesture before restarting.
				EnqueueActiveGestureUp();
				gestureMode = GestureMode.None;
				firstFingerId = null;
				secondFingerId = null;
			}

			if (firstFingerId == null || firstFingerId == fingerId)
			{
				firstFingerId = fingerId;
				HoldPosition = pos;
				HoldCurrentPosition = pos;
				previousSinglePanPos = pos;
				firstFingerDownTime = stopwatch.ElapsedMilliseconds;

				var snapped = Snap(pos);
				snapOffset = snapped - pos;
				if (snapOffset != int2.Zero || isUIInteraction(pos))
				{
					pos = snapped;
					HoldPosition = pos;
					HoldCurrentPosition = pos;
					gestureMode = GestureMode.DirectUIInteraction;
					queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.None, pos, int2.Zero, Modifiers.None, 0));
					queue.Enqueue(new MouseInput(MouseInputEvent.Down, MouseButton.Left, pos, int2.Zero, Modifiers.None, 1));
				}
				else
				{
					gestureMode = GestureMode.Undecided;
				}
			}
			else if (secondFingerId == null || secondFingerId == fingerId)
			{
				if (gestureMode == GestureMode.TwoFingerGesture && secondFingerId == fingerId)
				{
					secondFingerPos = pos;
					return;
				}

				secondFingerId = fingerId;
				secondFingerPos = pos;

				// Cancel any single finger gesture
				EnqueueActiveGestureUp();

				gestureMode = GestureMode.TwoFingerGesture;
				previousPanCenter = (HoldCurrentPosition + secondFingerPos) / 2;
				previousPinchDistance = (HoldCurrentPosition - secondFingerPos).Length;

				queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.None, previousPanCenter, int2.Zero, Modifiers.None, 0));
				queue.Enqueue(new MouseInput(MouseInputEvent.Down, MouseButton.Middle, previousPanCenter, int2.Zero, Modifiers.None, 0));
			}
		}

		public void OnFingerMotion(long fingerId, int2 pos)
		{
			if (firstFingerId == fingerId)
				HoldCurrentPosition = pos;
			else if (secondFingerId == fingerId)
				secondFingerPos = pos;

			// Two-finger gestures (Pan & Pinch-to-zoom)
			if (gestureMode == GestureMode.TwoFingerGesture && firstFingerId != null && secondFingerId != null)
			{
				var currentPanCenter = (HoldCurrentPosition + secondFingerPos) / 2;
				var panDelta = currentPanCenter - previousPanCenter;

				if (panDelta != int2.Zero)
					queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Middle, currentPanCenter, panDelta, Modifiers.None, 0));

				previousPanCenter = currentPanCenter;

				var currentPinchDistance = (HoldCurrentPosition - secondFingerPos).Length;
				var pinchDelta = currentPinchDistance - previousPinchDistance;

				if (Math.Abs(pinchDelta) > 15)
				{
					var zoomDelta = pinchDelta > 0 ? 1 : -1;
					queue.Enqueue(new MouseInput(MouseInputEvent.Scroll, MouseButton.None, currentPanCenter, new int2(0, zoomDelta), Modifiers.None, 0));
					previousPinchDistance = currentPinchDistance;
				}

				return;
			}

			if (gestureMode == GestureMode.DirectUIInteraction && firstFingerId != null)
			{
				queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Left, HoldCurrentPosition + snapOffset, int2.Zero, Modifiers.None, 0));
				return;
			}

			// Single finger gestures: Swipe (pan) vs Long-press (box selection)
			if (firstFingerId != null && secondFingerId == null)
			{
				var moveDistance = (HoldCurrentPosition - HoldPosition).Length;

				if (gestureMode == GestureMode.Undecided)
				{
					if (moveDistance > SwipeMoveThreshold && !OneFingerPan)
					{
						// Drag on the battlefield: draw a selection box (no hold timer, no long-press)
						gestureMode = GestureMode.BoxSelecting;
						queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.None, HoldPosition, int2.Zero, WorldModifiers, 0));
						queue.Enqueue(new MouseInput(MouseInputEvent.Down, MouseButton.Left, HoldPosition, int2.Zero, WorldModifiers, 0));
						queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Left, HoldCurrentPosition, int2.Zero, WorldModifiers, 0));
					}
					else if (moveDistance > SwipeMoveThreshold)
					{
						// Moved before threshold: Enter swipe-to-pan screen
						gestureMode = GestureMode.SingleFingerPanning;
						queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.None, HoldPosition, int2.Zero, Modifiers.None, 0));
						queue.Enqueue(new MouseInput(MouseInputEvent.Down, MouseButton.Middle, HoldPosition, int2.Zero, Modifiers.None, 0));
						var initialDelta = HoldCurrentPosition - HoldPosition;
						queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Middle, HoldCurrentPosition, initialDelta, Modifiers.None, 0));
						previousSinglePanPos = HoldCurrentPosition;
					}
				}
				else if (gestureMode == GestureMode.SingleFingerPanning)
				{
					var panDelta = HoldCurrentPosition - previousSinglePanPos;
					if (panDelta != int2.Zero)
					{
						queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Middle, HoldCurrentPosition, panDelta, Modifiers.None, 0));
						previousSinglePanPos = HoldCurrentPosition;
					}
				}
				else if (gestureMode == GestureMode.BoxSelecting)
				{
					queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.Left, HoldCurrentPosition, int2.Zero, WorldModifiers, 0));
				}
			}
		}

		public void OnFingerUp(long fingerId, int2 pos)
		{
			if (gestureMode == GestureMode.TwoFingerGesture)
			{
				if (firstFingerId == fingerId || secondFingerId == fingerId)
				{
					EnqueueActiveGestureUp();
					gestureMode = GestureMode.None;
					firstFingerId = null;
					secondFingerId = null;
				}

				return;
			}

			if (firstFingerId == fingerId)
			{
				firstFingerId = null;

				if (gestureMode == GestureMode.DirectUIInteraction)
				{
					queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Left, pos + snapOffset, int2.Zero, Modifiers.None, 1));
					snapOffset = int2.Zero;
				}
				else if (gestureMode == GestureMode.SingleFingerPanning)
				{
					queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Middle, pos, int2.Zero, Modifiers.None, 0));
				}
				else if (gestureMode == GestureMode.BoxSelecting)
				{
					queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Left, pos, int2.Zero, WorldModifiers, 0));
				}
				else if (gestureMode == GestureMode.Undecided)
				{
					// Tap: select, move, attack. A second tap close by within DoubleTapMs selects all of that type on screen.
					var now = stopwatch.ElapsedMilliseconds;
					var taps = now - lastTapTime <= DoubleTapMs && (pos - lastTapPos).Length <= DoubleTapDistance ? 2 : 1;
					lastTapTime = taps == 2 ? -10000 : now;
					lastTapPos = pos;
					queue.Enqueue(new MouseInput(MouseInputEvent.Move, MouseButton.None, pos, int2.Zero, WorldModifiers, 0));
					queue.Enqueue(new MouseInput(MouseInputEvent.Down, MouseButton.Left, pos, int2.Zero, WorldModifiers, taps));
					queue.Enqueue(new MouseInput(MouseInputEvent.Up, MouseButton.Left, pos, int2.Zero, WorldModifiers, taps));
				}

				gestureMode = GestureMode.None;
			}
			else if (secondFingerId == fingerId)
			{
				secondFingerId = null;
			}
		}
	}
}
