# Neon Precinct 0.3.0 — gap analysis vs reference (target-look.png)

Scope: game ART only (terrain, buildings, units, lighting, effects). The touch bar (A-MOVE, GUARD, STOP,
DEPLOY, ALL, CLEAR, STANCE, SET, 1-4, GAMES, CANCEL) and the sidebar/buttons stay exactly as they are in 0.2.1.
The reference's top bar, build palette and chat log are NOT adopted. No green chrome, original art only
(Blender procedural / CC0), 48x24 iso grid unchanged, no long-press.

| # | Area | Current 0.2.1 | Reference | How to close (Blender / OpenRA) | Disk |
|---|------|---------------|-----------|---------------------------------|------|
| 1 | Roads | flat grey tiles with magenta dots; dashed yellow on a few | real asphalt roads: white lane lines, crosswalk zebra, stop lines, curbs, sidewalks, wet reflections | new road tile set rendered in Blender (straight, corner, T, cross, crosswalk, road-end) as 48x24 tiles with curb/sidewalk transitions; glossy wet asphalt + puddles reflecting a neon env; template-based so maps autotile via TemplateCategory + map generator patch | ~3 MB PNG |
| 2 | Ground palette | uniform purple-grey, low contrast | dark desaturated blue-grey with saturated neon accents only on lights/emblems | grade terrain to value 0.08-0.18, sat <0.15; push saturation only into emissive pixels; drop the magenta floor dots | 0 |
| 3 | Buildings | clean boxes with window grids, one big roof plate | weathered steel+concrete, setbacks, pipes, AC units, antennae, ledges, lit lobbies, edge trim lights | new kitbash library in models.py: setback towers, parapets, pipes, vents, fire escapes; btex grime and streaks at higher scale; window variety per floor; 2-3 level silhouettes | sprites same size |
| 4 | Faction identity | colour only | police: blue shield with "MPD" lettering on HQ, holo signs; hackers: magenta skull on tower, graffiti | emissive decal meshes (shield, skull) and Blender text objects; HQ/barracks/lab redesigned per faction; emblem in team/remap colour where it should recolour | small |
| 5 | Billboards | small signs | big lit billboards ("SAFETY THROUGH SURVEILLANCE") | 3-4 billboard prop actors and rooftop billboards with original slogans; emissive panels with bloom | ~0.5 MB |
| 6 | Water / canal | none to little | canal with embankment walls, bridge, reflections | canal tile set (water + wall edges + bridge deck) using btex.water with neon reflection; bridge as tiles plus an optional bridge actor | ~1.5 MB |
| 7 | Props | few | trees, crates, barriers, streetlamps, rubble | prop actor sheets (CC0/procedural): small trees, crates, jersey barriers, lamps (with existing light pools), rubble piles | ~1 MB |
| 8 | Unit scale/detail | small (56-96 px), simple | chunkier, ~1.3-1.6x, panel detail, strong team colour, lightbars | rescale vehicle models 1.3x (frame 72-120 px), add wheels/tracks, lightbars, turrets, antenna; remap area enlarged so team colour reads; infantry 1.25x with silhouettes (helmet/shield vs hoodie) | +~30% sheet size |
| 9 | Air units | basic | hover car, police helicopter with a searchlight cone | heli model with rotor blur frames + additive searchlight cone sprite and a moving DynamicTerrainLightSource pool | small |
| 10 | Spider mechs | spider exists | magenta glowing spider mechs, drones | add leg-walk frames (8 frames x 32 facings is too big — use 4 frames x 16 facings) | ~2 MB |
| 11 | Fire/explosions | small explosion, light pulse | warm fire with glow, smoke, debris, burning buildings | new explosion/fire flipbooks rendered with Blender Mantaflow-free procedural (volume noise + emissive), plus WithDamageOverlay fire on damaged buildings and husks; light pulse warmer and larger | ~2 MB |
| 12 | Lighting | soft pools, slight bloom | cool blue/magenta rim on every edge + warm fire | stronger rim light in render (two coloured back lights: cyan from NE, magenta from NW) baked into sprites; keep 0.2.1 pools; do not darken the base level | 0 |
| 13 | Rubble/damage | husks only | rubble debris around destroyed blocks | destroyed building -> rubble actor sheet per footprint size | ~1 MB |

## Budget
About 5.6 GB free. Render frames to art/tmp and delete them after assembly; only the final PNG sheets are committed.
Expected growth of mods/neonprecinct/bits: about +15-20 MB. APK about +10 MB.

## Order of work (after approval)
1. Roads/sidewalk/crosswalk/canal tile set and palette grade (biggest visual win).
2. Faction HQ + emblems + billboards, building kitbash refresh.
3. Unit rescale and detail, heli searchlight, spider walk.
4. Fire/explosion/rubble effects, rim lighting pass.
5. Re-verify the vision/selection bounds after unit rescale (Selectable bounds scale with sprites).
