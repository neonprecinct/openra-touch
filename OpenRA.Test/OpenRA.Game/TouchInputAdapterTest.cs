#region Copyright & License Information
/*
 * Copyright (c) The OpenRA Developers and Contributors
 * This file is part of OpenRA, which is free software. It is made
 * available to you under the terms of the GNU General Public License
 * as published by the Free Software Foundation, either version 3 of
 * the License, or (at your option) any later version. For more
 * information, see COPYING.
 */
#endregion

using System.Collections.Generic;
using System.Threading;
using NUnit.Framework;

namespace OpenRA.Test
{
	[TestFixture]
	sealed class TouchInputAdapterTest
	{
		sealed class RecordingInputHandler : IInputHandler
		{
			public readonly List<MouseInput> Events = [];
			public void ModifierKeys(Modifiers mods) { }
			public void OnKeyInput(KeyInput input) { }
			public void OnMouseInput(MouseInput input) { Events.Add(input); }
			public void OnTextInput(string text) { }
		}

		static List<MouseInput> Drain(TouchInputAdapter adapter)
		{
			var handler = new RecordingInputHandler();
			adapter.PumpInputs(handler);
			return handler.Events;
		}

		static bool HasLeft(List<MouseInput> e, MouseInputEvent ev) => e.Exists(m => m.Button == MouseButton.Left && m.Event == ev);
		static bool HasMiddle(List<MouseInput> e, MouseInputEvent ev) => e.Exists(m => m.Button == MouseButton.Middle && m.Event == ev);

		[TestCase(TestName = "Holding a finger still never starts anything (no long-press)")]
		public void HoldDoesNothing()
		{
			var adapter = new TouchInputAdapter(_ => false);
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(1, new int2(200, 200));
			Thread.Sleep(1200);
			Assert.That(Drain(adapter), Is.Empty);
			Assert.That(adapter.IsHolding, Is.False);

			adapter.OnFingerUp(1, new int2(200, 200));
			var tap = Drain(adapter);
			Assert.That(HasLeft(tap, MouseInputEvent.Down) && HasLeft(tap, MouseInputEvent.Up), Is.True);
		}

		[TestCase(TestName = "One-finger drag draws a selection box; Reset releases it")]
		public void DragBoxSelects()
		{
			var adapter = new TouchInputAdapter(_ => false);
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(1, new int2(200, 200));
			adapter.OnFingerMotion(1, new int2(260, 240));
			var e = Drain(adapter);
			Assert.That(HasLeft(e, MouseInputEvent.Down), Is.True);
			Assert.That(HasMiddle(e, MouseInputEvent.Down), Is.False);

			adapter.Reset();
			Assert.That(adapter.HasActiveFinger(1), Is.False);
			Assert.That(HasLeft(Drain(adapter), MouseInputEvent.Up), Is.True);
		}

		[TestCase(TestName = "PAN toggle makes a one-finger drag pan the camera")]
		public void PanToggleSwipePans()
		{
			var adapter = new TouchInputAdapter(_ => false) { OneFingerPan = true };
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(2, new int2(200, 200));
			adapter.OnFingerMotion(2, new int2(250, 200));
			var pan = Drain(adapter);
			Assert.That(HasMiddle(pan, MouseInputEvent.Down), Is.True);
			Assert.That(pan.Exists(m => m.Button == MouseButton.Left), Is.False);

			adapter.OnFingerUp(2, new int2(250, 200));
			Assert.That(HasMiddle(Drain(adapter), MouseInputEvent.Up), Is.True);
		}

		[TestCase(TestName = "Duplicate finger down after missed finger up closes previous gesture")]
		public void DuplicateFingerDownEndsPreviousGesture()
		{
			var adapter = new TouchInputAdapter(_ => false);
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(0, new int2(150, 150));
			adapter.OnFingerMotion(0, new int2(220, 220));
			Assert.That(HasLeft(Drain(adapter), MouseInputEvent.Down), Is.True);

			adapter.OnFingerDown(0, new int2(300, 300));
			Assert.That(HasLeft(Drain(adapter), MouseInputEvent.Up), Is.True);
		}

		[TestCase(TestName = "Two-finger gesture release clears both active finger ids")]
		public void TwoFingerReleaseClearsBothFingers()
		{
			var adapter = new TouchInputAdapter(_ => false);
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(10, new int2(100, 100));
			adapter.OnFingerDown(11, new int2(200, 100));
			Assert.That(HasMiddle(Drain(adapter), MouseInputEvent.Down), Is.True);

			adapter.OnFingerUp(10, new int2(100, 100));
			Assert.That(HasMiddle(Drain(adapter), MouseInputEvent.Up), Is.True);
			Assert.That(adapter.HasActiveFinger(10), Is.False);
			Assert.That(adapter.HasActiveFinger(11), Is.False);
		}

		[TestCase(TestName = "Pinch emits zoom scroll events")]
		public void PinchZooms()
		{
			var adapter = new TouchInputAdapter(_ => false);
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(10, new int2(100, 100));
			adapter.OnFingerDown(11, new int2(200, 100));
			Drain(adapter);
			adapter.OnFingerMotion(11, new int2(300, 100));
			Assert.That(Drain(adapter).Exists(m => m.Event == MouseInputEvent.Scroll), Is.True);
		}

		[TestCase(TestName = "Double tap reports MultiTapCount 2; ADD toggle adds Shift")]
		public void DoubleTapAndStickyShift()
		{
			var adapter = new TouchInputAdapter(_ => false) { StickyShift = true };
			adapter.Reset();
			Drain(adapter);

			adapter.OnFingerDown(1, new int2(200, 200));
			adapter.OnFingerUp(1, new int2(200, 200));
			var first = Drain(adapter);
			Assert.That(first.TrueForAll(m => m.Modifiers.HasFlag(Modifiers.Shift)), Is.True);

			adapter.OnFingerDown(1, new int2(205, 202));
			adapter.OnFingerUp(1, new int2(205, 202));
			Assert.That(Drain(adapter).Exists(m => m.Event == MouseInputEvent.Up && m.MultiTapCount == 2), Is.True);
		}
	}
}
