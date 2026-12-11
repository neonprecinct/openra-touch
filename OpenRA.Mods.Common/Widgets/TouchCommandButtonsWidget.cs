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
using OpenRA.Mods.Common.Orders;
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
			public Func<bool> Visible = () => true;
		}

		readonly World world;
		readonly WorldRenderer worldRenderer;
		readonly List<TouchButton> buttons = [];
		TouchButton pressed;
		bool assignGroupMode;

		[ObjectCreator.UseCtor]
		public TouchCommandButtonsWidget(World world, WorldRenderer worldRenderer)
		{
			this.world = world;
			this.worldRenderer = worldRenderer;
		}

		public override void Initialize(WidgetArgs args)
		{
			base.Initialize(args);

			// Browser (WebAssembly) build: standard mouse + keyboard controls, no touch command bar.
			if (OperatingSystem.IsBrowser())
				IsVisible = () => false;
		}

		bool built;

		// Built lazily on first use so we can see which order buttons this mod's chrome really has
		// (Red Alert, Tiberian Dawn and Dune 2000 all differ a little). Missing ones are simply left out.
		void EnsureBuilt()
		{
			if (built || Ui.Root == null)
				return;

			built = true;

			// 0.2.1: trimmed to the essentials (sell/repair/power live on the sidebar in every mod).
			AddProxy("A-MOVE", "ATTACK_MOVE");
			AddProxy("GUARD", "GUARD");
			AddProxy("STOP", "STOP", danger: true);
			AddProxy("DEPLOY", "DEPLOY");
			buttons.Add(new TouchButton { Label = "ALL", Click = SelectAllOnScreen });
			buttons.Add(new TouchButton
			{
				Label = "CLEAR",
				Click = () => { world.CancelInputMode(); world.Selection.Clear(); },
				Disabled = () => world.Selection.Actors.Count == 0
			});

			// One stance button: each tap moves the selection to the next stance; the label shows the current one.
			var stance = new TouchButton { Label = "STANCE" };
			stance.Click = CycleStance;
			stance.Disabled = () =>
			{
				var cur = CurrentStance();
				stance.Label = cur == null ? "STANCE" : StanceLabel(cur.Value);
				return cur == null;
			};
			buttons.Add(stance);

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

			// Touch has no right-click: CANCEL does what right-clicking the production icon does, for a ready
			// building (also leaves placement mode) or the last item queued in the open production tab.
			buttons.Add(new TouchButton
			{
				Label = "CANCEL",
				Danger = true,
				Click = CancelProduction,
				Visible = () => FindCancelTarget().Item != null
			});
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

		static readonly UnitStance[] StanceCycle = [UnitStance.AttackAnything, UnitStance.Defend, UnitStance.ReturnFire, UnitStance.HoldFire];

		static string StanceLabel(UnitStance s)
		{
			return s switch
			{
				UnitStance.AttackAnything => "AGGRO",
				UnitStance.Defend => "DEFEND",
				UnitStance.ReturnFire => "RETURN",
				_ => "HOLD",
			};
		}

		IEnumerable<TraitPair<AutoTarget>> SelectedStanceActors()
		{
			return world.Selection.Actors
				.Where(a => a.Owner == world.LocalPlayer && a.IsInWorld)
				.SelectMany(a => a.TraitsImplementing<AutoTarget>()
					.Where(at => at.Info.EnableStances && !at.IsTraitDisabled)
					.Select(at => new TraitPair<AutoTarget>(a, at)));
		}

		UnitStance? CurrentStance()
		{
			foreach (var at in SelectedStanceActors())
				return at.Trait.PredictedStance;
			return null;
		}

		void CycleStance()
		{
			var cur = CurrentStance();
			if (cur == null)
				return;

			var idx = Array.IndexOf(StanceCycle, cur.Value);
			var next = StanceCycle[(idx + 1) % StanceCycle.Length];
			foreach (var at in SelectedStanceActors().ToList())
			{
				at.Trait.PredictedStance = next;
				world.IssueOrder(new Order("SetUnitStance", at.Actor, false) { ExtraData = (uint)next });
			}
		}

		(ProductionQueue Queue, ProductionItem Item) FindCancelTarget()
		{
			if (world.LocalPlayer == null)
				return (null, null);

			// A building waiting to be placed (whether or not placement mode is open).
			if (world.OrderGenerator is PlaceBuildingOrderGenerator pbog && pbog.PlacementQueue != null)
			{
				var done = pbog.PlacementQueue.AllQueued().FirstOrDefault(i => i.Done);
				if (done != null)
					return (pbog.PlacementQueue, done);
			}

			var palette = Ui.Root?.GetOrNull<ProductionPaletteWidget>("PRODUCTION_PALETTE");
			var queue = palette?.CurrentQueue;
			if (queue == null || !queue.Enabled || queue.Actor.Owner != world.LocalPlayer)
				return (null, null);

			var items = queue.AllQueued().ToList();
			if (items.Count == 0)
				return (null, null);

			return (queue, items.FirstOrDefault(i => i.Done) ?? items[^1]);
		}

		void CancelProduction()
		{
			var (queue, item) = FindCancelTarget();
			if (item == null)
				return;

			if (world.OrderGenerator is PlaceBuildingOrderGenerator)
				world.CancelInputMode();

			var faction = world.LocalPlayer.Faction.InternalName;
			Game.Sound.PlayNotification(world.Map.Rules, world.LocalPlayer, "Speech", queue.Info.CancelledAudio, faction);
			TextNotificationsManager.AddTransientLine(world.LocalPlayer, queue.Info.CancelledTextNotification);
			world.IssueOrder(Order.CancelProduction(queue.Actor, item.Item, 1));
		}

		List<TouchButton> VisibleButtons()
		{
			EnsureBuilt();
			return buttons.Where(b => b.Visible()).ToList();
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

		Rectangle ButtonRect(int index)
		{
			var rb = EventBounds;
			var w = (rb.Width - Gap * (Columns + 1)) / Columns;
			var col = index % Columns;
			var row = index / Columns;
			return new Rectangle(rb.X + Gap + col * (w + Gap), rb.Y + Gap + row * (ButtonHeight + Gap), w, ButtonHeight);
		}

		public override Rectangle EventBounds
		{
			get
			{
				// The bar hugs the bottom of its slot and is only as tall as its visible rows.
				var rb = RenderBounds;
				var count = VisibleButtons().Count;
				var rows = (count + Columns - 1) / Columns;
				var h = Math.Min(rb.Height, Gap + rows * (ButtonHeight + Gap));
				return new Rectangle(rb.X, rb.Bottom - h, rb.Width, h);
			}
		}

		TouchButton HitTest(int2 pos)
		{
			var vis = VisibleButtons();
			for (var i = 0; i < vis.Count; i++)
				if (ButtonRect(i).Contains(pos))
					return vis[i];
			return null;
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
				if (hit != null && hit == pressed && !hit.Disabled())
				{
					hit.Click();
					Game.Sound.PlayNotification(world.Map.Rules, world.LocalPlayer, "Sounds", "ClickSound", null);
				}

				pressed = null;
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
			WidgetUtils.FillRectWithColor(EventBounds, Panel);
			var font = Game.Renderer.Fonts[Font];
			var small = Game.Renderer.Fonts[SmallFont];
			var vis = VisibleButtons();
			for (var i = 0; i < vis.Count; i++)
			{
				var b = vis[i];
				var r = ButtonRect(i);
				var active = b.Active();
				var disabled = b.Disabled();
				var face = active ? ActiveFace : (b == pressed ? FacePressed : Face);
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
