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

using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Primitives;
using OpenRA.Traits;
using OpenRA.Widgets;

namespace OpenRA.Mods.Common.Widgets
{
	/// <summary>
	/// OpenRA Touch: a finger-sized command/modifier bar. Every action is an explicit tap (no long-press).
	/// Order buttons reuse the hidden COMMAND_BAR buttons (CommandBarLogic) so behaviour matches the desktop game.
	/// </summary>
	public class TouchCommandButtonsWidget : Widget
	{
		public int Columns = 2;
		public int ButtonHeight = 50;
		public int Gap = 4;
		public string Font = "Bold";
		public string SmallFont = "TinyBold";

		// Charcoal / steel-blue chrome, amber for active toggles, red edge for STOP. No green.
		static readonly Color Panel = Color.FromArgb(170, 12, 14, 20);
		static readonly Color Face = Color.FromArgb(225, 34, 40, 54);
		static readonly Color FacePressed = Color.FromArgb(240, 70, 84, 110);
		static readonly Color Edge = Color.FromArgb(255, 96, 116, 148);
		static readonly Color ActiveFace = Color.FromArgb(240, 150, 96, 18);
		static readonly Color ActiveEdge = Color.FromArgb(255, 255, 190, 70);
		static readonly Color StopEdge = Color.FromArgb(255, 210, 70, 60);
		static readonly Color TextColor = Color.FromArgb(255, 236, 238, 244);
		static readonly Color DisabledText = Color.FromArgb(255, 110, 116, 128);

		sealed class TouchButton
		{
			public string Label;
			public Action Click;
			public Func<bool> Active = () => false;
			public Func<bool> Disabled = () => false;
			public bool Danger;
		}

		readonly World world;
		readonly WorldRenderer worldRenderer;
		readonly List<TouchButton> buttons = [];
		int pressed = -1;
		bool assignGroupMode;

		[ObjectCreator.UseCtor]
		public TouchCommandButtonsWidget(World world, WorldRenderer worldRenderer)
		{
			this.world = world;
			this.worldRenderer = worldRenderer;
		}

		bool built;

		// Built lazily on first use so we can see which order buttons this mod's chrome really has
		// (Red Alert, Tiberian Dawn and Dune 2000 all differ a little). Missing ones are simply left out.
		void EnsureBuilt()
		{
			if (built || Ui.Root == null)
				return;

			built = true;
			var touch = TouchInputAdapter.Instance;

			AddProxy("A-MOVE", "ATTACK_MOVE");
			AddProxy("FORCE", "FORCE_ATTACK");
			AddProxy("GUARD", "GUARD");
			AddProxy("STOP", "STOP", danger: true);
			AddProxy("DEPLOY", "DEPLOY");
			AddProxy("SCATTER", "SCATTER");
			buttons.Add(new TouchButton
			{
				Label = "ADD",
				Click = () => touch.StickyShift = !touch.StickyShift,
				Active = () => touch.StickyShift
			});
			buttons.Add(new TouchButton
			{
				Label = "TYPE",
				Click = SelectSameTypeOnScreen,
				Disabled = () => world.Selection.Actors.Count == 0
			});
			buttons.Add(new TouchButton { Label = "ALL", Click = SelectAllOnScreen });
			buttons.Add(new TouchButton
			{
				Label = "CLEAR",
				Click = () => { world.CancelInputMode(); world.Selection.Clear(); },
				Disabled = () => world.Selection.Actors.Count == 0
			});
			buttons.Add(new TouchButton
			{
				Label = "PAN",
				Click = () => touch.OneFingerPan = !touch.OneFingerPan,
				Active = () => touch.OneFingerPan
			});
			buttons.Add(new TouchButton
			{
				Label = "SET",
				Click = () => assignGroupMode = !assignGroupMode,
				Active = () => assignGroupMode
			});

			for (var i = 0; i < 4; i++)
			{
				var group = i;
				buttons.Add(new TouchButton
				{
					Label = (i + 1).ToString(System.Globalization.CultureInfo.InvariantCulture),
					Click = () => GroupTapped(group),
					Active = () => GroupIsSelected(group),
					Disabled = () => world.ControlGroups == null || (!assignGroupMode && !world.ControlGroups.GetActorsInControlGroup(group).Any())
				});
			}

			// Stances (the small stance bar is hidden on touch)
			AddProxy("AGGRO", "STANCE_ATTACKANYTHING");
			AddProxy("DEFEND", "STANCE_DEFEND");
			AddProxy("RETURN", "STANCE_RETURNFIRE");
			AddProxy("HOLD", "STANCE_HOLDFIRE");

			// Sidebar actions as finger-sized buttons (only the ones this mod has).
			AddProxy("SELL", "SELL_BUTTON");
			AddProxy("REPAIR", "REPAIR_BUTTON");
			AddProxy("POWER", "POWER_BUTTON");
			// Back to the game picker. Needs two taps (first arms it for 3 s) so a stray tap can't end a match.
			var gamesArmedUntil = 0L;
			var games = new TouchButton { Label = "GAMES" };
			games.Click = () =>
			{
				var now = Game.RunTime;
				if (now < gamesArmedUntil)
					Game.ExitToPickerOrQuit();
				else
					gamesArmedUntil = now + 3000;
			};
			games.Active = () =>
			{
				var armed = Game.RunTime < gamesArmedUntil;
				games.Label = armed ? "SURE?" : "GAMES";
				return armed;
			};
			buttons.Add(games);
		}

		void AddProxy(string label, string id, bool danger = false)
		{
			if (Ui.Root?.GetOrNull<ButtonWidget>(id) == null)
				return;

			buttons.Add(new TouchButton
			{
				Label = label,
				Danger = danger,
				Click = () =>
				{
					var b = Ui.Root?.GetOrNull<ButtonWidget>(id);
					if (b != null && !b.IsDisabled())
						b.OnClick();
				},
				Active = () =>
				{
					var b = Ui.Root?.GetOrNull<ButtonWidget>(id);
					return b != null && b.IsHighlighted();
				},
				Disabled = () =>
				{
					var b = Ui.Root?.GetOrNull<ButtonWidget>(id);
					return b == null || b.IsDisabled();
				}
			});
		}

		void GroupTapped(int group)
		{
			if (world.ControlGroups == null)
				return;

			if (assignGroupMode)
			{
				if (world.Selection.Actors.Count > 0)
					world.ControlGroups.CreateControlGroup(group);
				assignGroupMode = false;
			}
			else
				world.ControlGroups.SelectControlGroup(group);
		}

		bool GroupIsSelected(int group)
		{
			if (world.ControlGroups == null)
				return false;

			var actors = world.ControlGroups.GetActorsInControlGroup(group).ToList();
			return actors.Count > 0 && actors.Count == world.Selection.Actors.Count && actors.All(world.Selection.Contains);
		}

		void SelectAllOnScreen()
		{
			var players = SelectionUtils.GetPlayersToIncludeInSelection(world);
			var sel = SelectionUtils.SelectActorsOnScreen(world, worldRenderer, null, players)
				.SubsetWithHighestSelectionPriority(Modifiers.None).ToList();
			world.Selection.Combine(world, sel, TouchInputAdapter.Instance.StickyShift, false);
		}

		void SelectSameTypeOnScreen()
		{
			var classes = world.Selection.Actors
				.Select(a => a.TraitOrDefault<ISelectable>()?.Class)
				.Where(c => c != null).Distinct().ToList();
			if (classes.Count == 0)
				return;

			var players = SelectionUtils.GetPlayersToIncludeInSelection(world);
			var sel = SelectionUtils.SelectActorsOnScreen(world, worldRenderer, classes, players).ToList();
			world.Selection.Combine(world, sel, false, false);
		}

		Rectangle ButtonRect(int index)
		{
			EnsureBuilt();
			var rb = RenderBounds;
			var w = (rb.Width - Gap * (Columns + 1)) / Columns;
			var col = index % Columns;
			var row = index / Columns;
			return new Rectangle(rb.X + Gap + col * (w + Gap), rb.Y + Gap + row * (ButtonHeight + Gap), w, ButtonHeight);
		}

		public override Rectangle EventBounds
		{
			get
			{
				EnsureBuilt();
				var rb = RenderBounds;
				var rows = (buttons.Count + Columns - 1) / Columns;
				return new Rectangle(rb.X, rb.Y, rb.Width, Gap + rows * (ButtonHeight + Gap));
			}
		}

		int HitTest(int2 pos)
		{
			EnsureBuilt();
			for (var i = 0; i < buttons.Count; i++)
				if (ButtonRect(i).Contains(pos))
					return i;
			return -1;
		}

		bool failed;

		public override bool HandleMouseInput(MouseInput mi)
		{
			if (failed)
				return false;

			try
			{
				return HandleMouseInputInner(mi);
			}
			catch (Exception e)
			{
				// Never let the touch bar take the game down: log it and switch the bar off.
				failed = true;
				Log.Write("exception", "TouchCommandButtons input failed, bar disabled: " + e);
				return false;
			}
		}

		bool HandleMouseInputInner(MouseInput mi)
		{
			if (mi.Button != MouseButton.Left)
				return false;

			if (mi.Event == MouseInputEvent.Down)
			{
				if (!EventBounds.Contains(mi.Location) || !TakeMouseFocus(mi))
					return false;
				pressed = HitTest(mi.Location);
				return true;
			}

			if (mi.Event == MouseInputEvent.Up)
			{
				if (!HasMouseFocus)
					return false;

				var hit = HitTest(mi.Location);
				if (hit >= 0 && hit == pressed && !buttons[hit].Disabled())
				{
					buttons[hit].Click();
					Game.Sound.PlayNotification(world.Map.Rules, world.LocalPlayer, "Sounds", "ClickSound", null);
				}

				pressed = -1;
				YieldMouseFocus(mi);
				return true;
			}

			return HasMouseFocus;
		}

		public override void Draw()
		{
			if (failed || world.LocalPlayer == null || world.IsGameOver)
				return;

			try
			{
				DrawInner();
			}
			catch (Exception e)
			{
				failed = true;
				Log.Write("exception", "TouchCommandButtons draw failed, bar disabled: " + e);
			}
		}

		void DrawInner()
		{
			EnsureBuilt();

			WidgetUtils.FillRectWithColor(EventBounds, Panel);
			var font = Game.Renderer.Fonts[Font];
			var small = Game.Renderer.Fonts[SmallFont];
			for (var i = 0; i < buttons.Count; i++)
			{
				var b = buttons[i];
				var r = ButtonRect(i);
				var active = b.Active();
				var disabled = b.Disabled();
				var face = active ? ActiveFace : (i == pressed ? FacePressed : Face);
				var edge = active ? ActiveEdge : (b.Danger ? StopEdge : Edge);

				WidgetUtils.FillRectWithColor(r, edge);
				WidgetUtils.FillRectWithColor(new Rectangle(r.X + 2, r.Y + 2, r.Width - 4, r.Height - 4), face);

				var f = font.Measure(b.Label).X <= r.Width - 8 ? font : small;
				var size = f.Measure(b.Label);
				var pos = new System.Numerics.Vector2(r.X + (r.Width - size.X) / 2, r.Y + (r.Height - size.Y) / 2);
				f.DrawTextWithShadow(b.Label, pos, disabled ? DisabledText : TextColor, Color.Black, 1);
			}
		}
	}
}
