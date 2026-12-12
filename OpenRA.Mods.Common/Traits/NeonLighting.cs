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
using System.Numerics;
using OpenRA.Effects;
using OpenRA.GameRules;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

// OpenRA Touch / Neon Precinct: render-only dynamic lights on top of TerrainLighting.
// None of this affects the simulation: lights only change how terrain and sprites are tinted,
// and they are only shown when the render player can see the light's position.
namespace OpenRA.Mods.Common.Effects
{
	public sealed class TerrainLightFlash : IEffect
	{
		readonly TerrainLighting lighting;
		readonly WPos pos;
		readonly WDist range;
		readonly float intensity;
		readonly Vector3 tint;
		readonly int duration;
		int tick;
		int token = -1;

		public TerrainLightFlash(World world, WPos pos, WDist range, float intensity, Vector3 tint, int duration)
		{
			lighting = world.WorldActor.TraitOrDefault<TerrainLighting>();
			this.pos = pos;
			this.range = range;
			this.intensity = intensity;
			this.tint = tint;
			this.duration = duration < 1 ? 1 : duration;
			if (lighting != null)
				token = lighting.AddLightSource(pos, range, intensity, tint);
		}

		public static bool VisibleToRenderPlayer(World world, WPos pos)
		{
			var rp = world.RenderPlayer;
			return rp == null || rp.Shroud.IsVisible(pos);
		}

		public void Tick(World world)
		{
			tick++;
			if (lighting == null || tick >= duration)
			{
				if (lighting != null && token >= 0)
					lighting.RemoveLightSource(token);
				token = -1;
				world.AddFrameEndTask(w => w.Remove(this));
				return;
			}

			// Fade with an ease-out curve; re-tint only every other tick to keep the terrain updates cheap.
			if ((tick & 1) == 0)
			{
				var k = 1f - (float)tick / duration;
				k *= k;
				lighting.RemoveLightSource(token);
				token = lighting.AddLightSource(pos, range, intensity * k, tint * k);
			}
		}

		public IEnumerable<IRenderable> Render(WorldRenderer r) { return []; }
	}
}

namespace OpenRA.Mods.Common.Warheads
{
	[Desc("Briefly lights up the terrain and units around the impact (render-only).")]
	public class LightFlashWarhead : Warhead
	{
		public readonly WDist Range = new(3072);
		public readonly float Intensity = 0.35f;
		public readonly float RedTint = 0.35f;
		public readonly float GreenTint = 0.2f;
		public readonly float BlueTint = 0.05f;

		[Desc("Fade time in ticks.")]
		public readonly int Duration = 10;

		public override void DoImpact(in Target target, WarheadArgs args)
		{
			var world = args.SourceActor.World;
			var pos = target.CenterPosition;
			if (!Effects.TerrainLightFlash.VisibleToRenderPlayer(world, pos))
				return;

			var tint = new Vector3(RedTint, GreenTint, BlueTint);
			world.AddFrameEndTask(w => w.Add(new Effects.TerrainLightFlash(w, pos, Range, Intensity, tint, Duration)));
		}
	}
}

namespace OpenRA.Mods.Common.Traits
{
	[Desc("Short warm light flash at the muzzle whenever the actor fires (render-only).")]
	public class WithMuzzleLightInfo : ConditionalTraitInfo
	{
		public readonly WDist Range = new(2048);
		public readonly float Intensity = 0.3f;
		public readonly float RedTint = 0.4f;
		public readonly float GreenTint = 0.25f;
		public readonly float BlueTint = 0.08f;
		public readonly int Duration = 4;

		[Desc("Minimum ticks between two flashes from this actor.")]
		public readonly int Cooldown = 6;

		public override object Create(ActorInitializer init) { return new WithMuzzleLight(this); }
	}

	public class WithMuzzleLight : ConditionalTrait<WithMuzzleLightInfo>, INotifyAttack
	{
		int lastFlash = -1000;

		public WithMuzzleLight(WithMuzzleLightInfo info)
			: base(info) { }

		void INotifyAttack.Attacking(Actor self, in Target target, Armament a, Barrel barrel)
		{
			if (IsTraitDisabled || self.World.WorldTick - lastFlash < Info.Cooldown)
				return;

			var pos = self.CenterPosition + (barrel != null ? a.MuzzleOffset(self, barrel) : WVec.Zero);
			if (!Effects.TerrainLightFlash.VisibleToRenderPlayer(self.World, pos))
				return;

			lastFlash = self.World.WorldTick;
			var info = Info;
			var tint = new Vector3(info.RedTint, info.GreenTint, info.BlueTint);
			self.World.AddFrameEndTask(w => w.Add(new Effects.TerrainLightFlash(w, pos, info.Range, info.Intensity, tint, info.Duration)));
		}

		void INotifyAttack.PreparingAttack(Actor self, in Target target, Armament a, Barrel barrel) { }
	}

	[Desc("A light that follows the actor at a body-relative offset (headlights) and/or flickers like a failing neon sign.",
		"Render-only: shown only while the render player can see the actor. Requires TerrainLighting on the world.")]
	public class DynamicTerrainLightSourceInfo : ConditionalTraitInfo, Requires<BodyOrientationInfo>
	{
		[Desc("Offset from the actor center in body coordinates (forward is -Y in body space for OpenRA vehicles).")]
		public readonly WVec LocalOffset = WVec.Zero;

		[Desc("Unrotated world-space offset (e.g. to throw a building's light pool onto the street in front of it).")]
		public readonly WVec WorldOffset = WVec.Zero;

		public readonly WDist Range = new(2048);
		public readonly float Intensity = 0.2f;
		public readonly float RedTint = 0.1f;
		public readonly float GreenTint = 0.1f;
		public readonly float BlueTint = 0.1f;

		[Desc("Recompute the light position at most every N ticks.")]
		public readonly int UpdateInterval = 4;

		[Desc("Only move the light when it is at least this far from where it was last placed.")]
		public readonly WDist MoveThreshold = new(256);

		[Desc("Average ticks between flickers (0 = steady).")]
		public readonly int FlickerInterval = 0;

		[Desc("How long a flicker lasts in ticks.")]
		public readonly int FlickerLength = 3;

		public override object Create(ActorInitializer init) { return new DynamicTerrainLightSource(init.Self, this); }
	}

	public class DynamicTerrainLightSource : ConditionalTrait<DynamicTerrainLightSourceInfo>, ITick, INotifyRemovedFromWorld
	{
		readonly TerrainLighting lighting;
		readonly BodyOrientation body;
		int token = -1;
		WPos placed;
		bool dimmed;
		int timer;
		int flickerTimer;

		public DynamicTerrainLightSource(Actor self, DynamicTerrainLightSourceInfo info)
			: base(info)
		{
			lighting = self.World.WorldActor.TraitOrDefault<TerrainLighting>();
			body = self.Trait<BodyOrientation>();
			flickerTimer = info.FlickerInterval > 0 ? self.World.LocalRandom.Next(info.FlickerInterval, info.FlickerInterval * 3) : 0;
		}

		WPos LightPos(Actor self)
		{
			var pos = self.CenterPosition + Info.WorldOffset;
			if (Info.LocalOffset == WVec.Zero)
				return pos;

			return pos + body.LocalToWorld(Info.LocalOffset.Rotate(body.QuantizeOrientation(self.Orientation)));
		}

		void Remove()
		{
			if (token >= 0 && lighting != null)
				lighting.RemoveLightSource(token);
			token = -1;
		}

		void Place(WPos pos)
		{
			Remove();
			var k = dimmed ? 0.15f : 1f;
			token = lighting.AddLightSource(pos, Info.Range, Info.Intensity * k, new Vector3(Info.RedTint, Info.GreenTint, Info.BlueTint) * k);
			placed = pos;
		}

		void ITick.Tick(Actor self)
		{
			if (lighting == null)
				return;

			if (IsTraitDisabled || !self.IsInWorld || (self.World.RenderPlayer != null && !self.CanBeViewedByPlayer(self.World.RenderPlayer)))
			{
				Remove();
				return;
			}

			var changed = false;
			if (Info.FlickerInterval > 0 && --flickerTimer <= 0)
			{
				dimmed = !dimmed;
				flickerTimer = dimmed ? Info.FlickerLength + self.World.LocalRandom.Next(0, Info.FlickerLength + 1)
					: self.World.LocalRandom.Next(Info.FlickerInterval / 2, Info.FlickerInterval * 2);
				changed = true;
			}

			if (token < 0)
			{
				Place(LightPos(self));
				return;
			}

			if (--timer > 0 && !changed)
				return;

			timer = Info.UpdateInterval;
			var pos = LightPos(self);
			if (changed || (pos - placed).LengthSquared >= Info.MoveThreshold.LengthSquared)
				Place(pos);
		}

		void INotifyRemovedFromWorld.RemovedFromWorld(Actor self) { Remove(); }

		protected override void TraitDisabled(Actor self) { Remove(); }
	}
}
