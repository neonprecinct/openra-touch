#!/usr/bin/env python3
"""0.2.1 post-processing, part 2: tax blocks, lighting, street lamps, bloom, menu music. Idempotent."""
import re, os, sys, glob, struct, math, random, colorsys
import numpy as np
from PIL import Image, ImageFilter, PngImagePlugin
sys.path.insert(0, '/workspace/cyber-rts/art'); sys.path.insert(0, '/workspace/cyber-rts/gen')
from manifest import CITY, building_geom, HEIGHT_PX
from pngmeta import save_sheet
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
R = lambda p: os.path.join(MOD, p)
def rd(p): return open(R(p)).read()
def wr(p, s): open(R(p), 'w').write(s)

def append_once(p, mark, text):
    s = rd(p)
    if mark in s: return False
    wr(p, s.rstrip('\n') + '\n\n' + text.strip('\n') + '\n'); return True

def insert_into_actor(s, actor, lines):
    """insert trait lines right after 'actor:' header."""
    hdr = actor + ':\n'
    i = s.find('\n' + hdr) + 1 if not s.startswith(hdr) else 0
    if i == 0 and not s.startswith(hdr): return s, False
    j = i + len(hdr)
    return s[:j] + ''.join(l + '\n' for l in lines) + s[j:], True

# ------------------------------------------------------------ tax blocks
NEON = [(0.05, 0.30, 0.36), (0.36, 0.05, 0.30), (0.36, 0.27, 0.04)]
def neon_for(bid): return NEON[sum(map(ord, bid)) % 3]
tax_ids = sorted(b for b, (w, h, ht) in CITY.items() if w * h >= 4)
rules = ['# np021-tax', '^TaxBlock:', '\tInherits: ^CityBuilding', '\tInherits@shape: ^1x1Shape', '\t-RadarColorFromTerrain:',
 '\tTooltip:', '\t\tName: actor-taxblock-name', '\t\tShowOwnerRow: true',
 '\tHealth:', '\t\tHP: 200000', '\tArmor:', '\t\tType: Concrete', '\tDamageMultiplier@TOUGH:', '\t\tModifier: 50',
 '\tTargetable:', '\t\tTargetTypes: GroundActor, Structure',
 '\tChangesHealth:', '\t\tPercentageStep: 1', '\t\tDelay: 50', '\t\tStartIfBelow: 100', '\t\tDamageCooldown: 375',
 '\tSoundOnDamageTransition:', '\t\tDamagedSounds: expl_small.wav', '\t\tDestroyedSounds: expl_building.wav',
 '\tFireWarheadsOnDeath:', '\t\tType: Footprint', '\t\tWeapon: BuildingExplode', '\t\tEmptyWeapon: BuildingExplode',
 '\tCaptureManager:', '\t\tBeingCapturedCondition: being-captured',
 '\tCapturable:', '\t\tTypes: cityblock', '\tCapturableProgressBar:', '\tCapturableProgressBlink:',
 '\tCaptureNotification:', '\t\tTextNotification: notification-taxblock-captured',
 '\tGrantConditionOnCombatantOwner:', '\t\tCondition: taxed',
 '\tCashTrickler:', '\t\tRequiresCondition: taxed', '\t\tInterval: 375', '\t\tInitialDelay: 375', '\t\tAmount: 25', '\t\tShowTicks: true', '\t\tDisplayDuration: 40',
 '\tWithTextDecoration@TAX:', '\t\tText: $', '\t\tFont: Bold', '\t\tUsePlayerColor: true', '\t\tPosition: Top', '\t\tMargin: 0, 4',
 '\t\tRequiresCondition: taxed', '\t\tValidRelationships: Ally, Neutral, Enemy',
 '\tMapEditorData:', '\t\tCategories: City', '']
for b in tax_ids:
    w, h, ht = CITY[b]
    rules += ['tx' + b[2:] + ':', '\tInherits: ^TaxBlock', '\tRenderSprites:', '\t\tImage: ' + b,
              '\tBuilding:', '\t\tFootprint: ' + ' '.join(['x' * w] * h), '\t\tDimensions: %d,%d' % (w, h),
              '\tWithIdleOverlay@TAXMARK:', '\t\tImage: taxmark', '\t\tSequence: ' + b, '\t\tPalette: player', '\t\tIsPlayerPalette: true', '']
append_once('rules/misc.yaml', '# np021-tax', '\n'.join(rules))

# infantry capture blocks over time; engineers too (not consumed)
s = rd('rules/defaults.yaml')
if 'Captures@CITY' not in s:
    s, ok = insert_into_actor(s, '^Soldier', ['\tCaptureManager:', '\tCaptures@CITY:', '\t\tCaptureTypes: cityblock', '\t\tCaptureDelay: 250',
        '\t\tConsumedByCapture: False', '\t\tPlayerExperience: 5', '\t\tEnterCursor: capture', '\t\tEnterBlockedCursor: move-blocked'])
    assert ok; wr('rules/defaults.yaml', s)

# AI captures blocks
s = rd('rules/ai.yaml')
if 'CaptureManagerBotModule' not in s:
    s, ok = insert_into_actor(s, 'Player', ['\tCaptureManagerBotModule:', '\t\tRequiresCondition: enable-rush-ai || enable-normal-ai || enable-turtle-ai',
        '\t\tCapturingActorTypes: riot, hkr, peng, heng', '\t\tCapturableActorTypes: ' + ', '.join('tx' + b[2:] for b in tax_ids),
        '\t\tMinimumCaptureDelay: 250', '\t\tMaximumCaptureTargetOptions: 6', '\t\tCheckCaptureTargetsForVisibility: false'])
    assert ok; wr('rules/ai.yaml', s)

# taxmark sprites: a holographic remap-green ring + beacon floating over the roof
os.makedirs(R('bits'), exist_ok=True)
seq = ['# np021-taxmark', 'taxmark:']
for n in sorted(set(CITY[b][0] + CITY[b][1] for b in tax_ids)):
    W = n * 24 + 8; H = n * 12 + 36; cx, cy = W / 2, H - n * 6 - 4
    frames = []
    for f in range(8):
        k = 0.75 + 0.25 * math.sin(f / 8 * 2 * math.pi)
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        rx, ry = n * 9 * (0.92 + 0.08 * k), n * 4.5 * (0.92 + 0.08 * k)
        d = np.sqrt(((xx + .5 - cx) / rx) ** 2 + ((yy + .5 - cy) / ry) ** 2)
        ring = np.clip(1 - np.abs(d - 1) * rx / 1.6, 0, 1)
        glow = np.clip(1 - np.abs(d - 1) * rx / 5, 0, 1) * 0.35
        beam = np.clip(1 - np.abs(xx + .5 - cx) / 1.6, 0, 1) * ((yy < cy) & (yy > cy - 22 - 4 * k)) * np.clip((yy - (cy - 26)) / 10, 0.2, 1)
        chip = np.clip(1 - (np.abs(xx + .5 - cx) / 4 + np.abs(yy + .5 - (cy - 26 - 2 * k)) / 4), 0, 1) * 2
        a = np.clip(np.maximum.reduce([ring * k, glow * k, beam * 0.8, np.clip(chip, 0, 1)]), 0, 1)
        img = np.zeros((H, W, 4), np.uint8)
        lum = np.clip(0.55 + 0.45 * np.maximum(ring, np.clip(chip, 0, 1)), 0, 1)
        img[..., 1] = (255 * lum).astype(np.uint8)  # pure green hue -> player colour via PlayerColorShift
        img[..., 3] = (a * 235).astype(np.uint8)
        frames.append(Image.fromarray(img, 'RGBA'))
    save_sheet(frames, R('bits/taxmark%d.png' % n))
    for b in tax_ids:
        w, h, ht = CITY[b]
        if w + h != n: continue
        dy_roof = -int(round(ht * HEIGHT_PX))
        seq += ['\t%s:' % b, '\t\tFilename: taxmark%d.png' % n, '\t\tLength: 8', '\t\tTick: 120', '\t\tZOffset: 4',
                '\t\tOffset: 0,%d' % (dy_roof + H // 2 - int(cy))]
append_once('sequences/units.yaml', '# np021-taxmark', '\n'.join(seq))

# fluent
append_once('fluent/neon.ftl', 'actor-taxblock-name', '''## Tax blocks
actor-taxblock-name = Tax Block
notification-taxblock-captured = City block captured. Tax revenue incoming.''')

# ------------------------------------------------------------ maps: tax blocks + street lamps
def m2c(u, v): y = (v - (v & 1)) // 2 - u; return (v - y, y)
def mapfix(name, home_per_spawn, central, max_lamps):
    folder = R('maps/' + name); y = open(os.path.join(folder, 'map.yaml')).read()
    if '# np021' in y: return 'skip'
    acts = re.findall(r'\t(Actor\d+): (\S+)\n\t\tOwner: (\S+)\n\t\tLocation: (-?\d+),(-?\d+)', y)
    spawns = [(int(x), int(yy)) for _, t, _, x, yy in acts if t == 'mpspawn']
    cands = [(a, t, int(x), int(yy)) for a, t, o, x, yy in acts if t in tax_ids]
    dist = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
    chosen = []
    def far_enough(c, sp=7): return all(dist(c[2:], d[2:]) >= sp for d in chosen)
    for sp in spawns:
        near = sorted((c for c in cands if 11 <= dist(c[2:], sp) <= 24), key=lambda c: dist(c[2:], sp))
        k = 0
        for c in near:
            if k >= home_per_spawn: break
            if far_enough(c) and min(dist(c[2:], s2) for s2 in spawns) >= 11: chosen.append(c); k += 1
    if spawns:
        def contest(c):
            ds = sorted(dist(c[2:], s2) for s2 in spawns); return ds[1] - ds[0]
        mid = sorted((c for c in cands if min(dist(c[2:], s2) for s2 in spawns) >= 14), key=contest)
        k = 0
        for c in mid:
            if k >= central: break
            if far_enough(c, 12): chosen.append(c); k += 1
    for a, t, x, yy in chosen:
        y = y.replace('\t%s: %s\n' % (a, t), '\t%s: tx%s\n' % (a, t[2:]), 1)
    # street lamps on sidewalks that touch a road
    b = open(os.path.join(folder, 'map.bin'), 'rb').read()
    U, V = struct.unpack('<HH', b[1:5]); tiles = {}
    o = 17
    for u in range(U):
        for v in range(V):
            t, i = struct.unpack('<HB', b[o:o + 3]); o += 3; tiles[m2c(u, v)] = t
    ROAD = {10, 11, 12, 13, 14}
    occupied = set()
    for a, t, o_, x, yy in acts:
        if t.startswith('cb') or t.startswith('tx'):
            w, h, _ = CITY['cb' + t[2:]]
            for i in range(w):
                for j in range(h): occupied.add((int(x) + i, int(yy) + j))
    spots = [c for c, t in tiles.items() if t == 20 and c not in occupied and any(tiles.get((c[0] + dx, c[1] + dy)) in ROAD for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    rnd = random.Random(name); rnd.shuffle(spots)
    lamps = []
    for c in spots:
        if len(lamps) >= max_lamps: break
        if all(abs(c[0] - l[0]) + abs(c[1] - l[1]) >= 6 for l in lamps): lamps.append(c)
    n0 = len(acts) + 50
    add = ''.join('\tLamp%d: streetlamp\n\t\tOwner: Neutral\n\t\tLocation: %d,%d\n' % (n0 + k, c[0], c[1]) for k, c in enumerate(lamps))
    y = y.rstrip('\n') + '\n' + add + '# np021\n'
    open(os.path.join(folder, 'map.yaml'), 'w').write(y)
    return '%s: %d tax blocks, %d lamps' % (name, len(chosen), len(lamps))
print(mapfix('precinct-13', 2, 4, 140))
print(mapfix('grid-lock', 2, 6, 320))
print(mapfix('shellmap', 0, 0, 60))
# shellmap: a couple of owned tax blocks for show + the menu theme
y = open(R('maps/shellmap/map.yaml')).read()
if 'BackgroundMusic' not in y:
    y = y.replace('# np021\n', '') + 'Rules:\n\tWorld:\n\t\tMusicPlaylist:\n\t\t\tBackgroundMusic: np-menu\n\t\t\tAllowMuteBackgroundMusic: true\n\t\t\tDisableWorldSounds: true\n# np021\n'
    open(R('maps/shellmap/map.yaml'), 'w').write(y)

# ------------------------------------------------------------ lighting
s = rd('rules/world.yaml')
if 'TerrainLighting:' not in s:
    # base ambient stays exactly at 0.2.0 brightness (Intensity 1, neutral tint); lights only add colour on top
    s, ok = insert_into_actor(s, 'World', ['\tTerrainLighting:', '\t\tIntensity: 1', '\t\tBinSize: 4'])
    assert ok
    s = s.replace('\tMusicPlaylist:\n', '\tMusicPlaylist:\n\t\tAllowMuteBackgroundMusic: true\n', 1)
    wr('rules/world.yaml', s)
if True:
    out = ['# np021-lights']
    for bid, (w, h, ht) in sorted(CITY.items()):
        r_, g_, b_ = neon_for(bid)
        rng = 1536 + (w + h) * 512
        for pre in ('cb', 'tx'):
            a = pre + bid[2:]
            if pre == 'tx' and bid not in tax_ids: continue
            if bid in ('cb11b', 'cb21b', 'cb22c'):   # a few failing neon signs flicker
                out += [a + ':', '\tDynamicTerrainLightSource@NEON:', '\t\tRange: %dc%d' % (rng // 1024, rng % 1024), '\t\tIntensity: 0.05',
                        '\t\tRedTint: %.2f' % r_, '\t\tGreenTint: %.2f' % g_, '\t\tBlueTint: %.2f' % b_, '\t\tFlickerInterval: 300', '\t\tFlickerLength: 4', '']
            else:
                out += [a + ':', '\tTerrainLightSource@NEON:', '\t\tRange: %dc%d' % (rng // 1024, rng % 1024), '\t\tIntensity: 0.04',
                        '\t\tRedTint: %.2f' % r_, '\t\tGreenTint: %.2f' % g_, '\t\tBlueTint: %.2f' % b_, '']
    out += ['streetlamp:', '\tRenderSprites:', '\tWithSpriteBody:', '\tBodyOrientation:', '\t\tQuantizedFacings: 1',
            '\tHiddenUnderShroud:', '\t\tType: CenterPosition', '\tImmobile:', '\t\tOccupiesSpace: false', '\tTerrainLightSource:', '\t\tRange: 2c768', '\t\tIntensity: 0.06',
            '\t\tRedTint: 0.34', '\t\tGreenTint: 0.21', '\t\tBlueTint: 0.06', '\tMapEditorData:', '\t\tCategories: City', '']
    city_lights = '\n'.join(out) + '\n'

# merge-friendly: OpenRA merges repeated top-level actor keys across files only, not within a file, so put
# per-actor additions for player buildings/units into a separate rules file.
extra = ['# np021 lighting for faction buildings and units']
for f in ('rules/structures.yaml',):
    for a in re.findall(r'^([ph][a-z0-9]+):', rd(f), re.M):
        t = (0.08, 0.14, 0.32) if a[0] == 'p' else (0.28, 0.05, 0.26)
        extra += [a + ':', '\tTerrainLightSource@NEON:', '\t\tRange: 3c0', '\t\tIntensity: 0.04', '\t\tRedTint: %.2f' % t[0], '\t\tGreenTint: %.2f' % t[1], '\t\tBlueTint: %.2f' % t[2], '']
units = rd('rules/units.yaml')
for a, body in re.findall(r'^([a-z0-9]+):\n((?:[\t ].*\n|\n)*)', units, re.M):
    if 'Inherits: ^Vehicle' in body or 'Inherits: ^TrackedVehicle' in body:
        extra += [a + ':', '\tDynamicTerrainLightSource@HEADLIGHTS:', '\t\tLocalOffset: 1536,0,0', '\t\tRange: 2c0', '\t\tIntensity: 0.05',
                  '\t\tRedTint: 0.22', '\t\tGreenTint: 0.21', '\t\tBlueTint: 0.16', '\t\tUpdateInterval: 3', '']
    if 'Armament' in body:
        inf = 'Inherits: ^Soldier' in body
        extra += [a + ':', '\tWithMuzzleLight:', '\t\tRange: %s' % ('1c512' if inf else '2c512'), '\t\tIntensity: %s' % ('0.18' if inf else '0.3'), '']
for a in re.findall(r'^([ph][a-z0-9]*turret|hsam|paa):', rd('rules/structures.yaml'), re.M):
    extra += [a + ':', '\tWithMuzzleLight:', '\t\tRange: 2c512', '\t\tIntensity: 0.3', '']
# collapse duplicate keys (same actor listed twice) into one block
blocks = {}; order = []
cur = None
for ln in extra[1:]:
    if ln and not ln.startswith('\t'):
        cur = ln[:-1]
        if cur not in blocks: blocks[cur] = []; order.append(cur)
    elif ln: blocks[cur].append(ln)
txt = extra[0] + '\n' + '\n'.join(k + ':\n' + '\n'.join(blocks[k]) + '\n' for k in order)
wr('rules/lighting.yaml', txt + '\n' + city_lights)
m = rd('mod.yaml')
if 'rules/lighting.yaml' not in m:
    m = m.replace('\tneonprecinct|rules/misc.yaml\n', '\tneonprecinct|rules/misc.yaml\n\tneonprecinct|rules/lighting.yaml\n', 1)
    assert 'rules/lighting.yaml' in m
    wr('mod.yaml', m)

# weapons: impact light
w = rd('weapons/weapons.yaml')
if 'LightFlash' not in w:
    out = []; blocks = re.split(r'(?m)^(?=\S)', w)
    for blk in blocks:
        name = blk.split(':', 1)[0]
        if 'CreateEffect' in blk or name in ('OrbitalStrike', 'BlackoutVirus'):
            if name == 'OrbitalStrike':
                add = '\tWarhead@Light: LightFlash\n\t\tRange: 12c0\n\t\tIntensity: 0.9\n\t\tRedTint: 0.5\n\t\tGreenTint: 0.6\n\t\tBlueTint: 0.9\n\t\tDuration: 75\n'
            elif name == 'BlackoutVirus':
                add = '\tWarhead@Light: LightFlash\n\t\tRange: 10c0\n\t\tIntensity: 0.6\n\t\tRedTint: 0.6\n\t\tGreenTint: 0.1\n\t\tBlueTint: 0.6\n\t\tDuration: 60\n'
            elif 'Explode' in name:
                add = '\tWarhead@Light: LightFlash\n\t\tRange: 4c0\n\t\tIntensity: 0.45\n\t\tDuration: 16\n'
            else:
                add = '\tWarhead@Light: LightFlash\n\t\tRange: 2c512\n\t\tIntensity: 0.3\n\t\tDuration: 10\n'
            blk = blk.rstrip('\n') + '\n' + add + '\n'
        out.append(blk)
    wr('weapons/weapons.yaml', ''.join(out))

# street lamp sprite (pole + sodium head with a soft halo) and its sequence
Wl, Hl = 24, 64
yy, xx = np.mgrid[0:Hl, 0:Wl].astype(float)
img = np.zeros((Hl, Wl, 4), float)
pole = (np.abs(xx + .5 - 9) < 1.2) & (yy > 10) & (yy < 60)
arm = (yy > 9.5) & (yy < 11.5) & (xx > 8) & (xx < 16)
img[pole | arm] = (52, 56, 66, 255)
img[pole & (xx < 9)] = (78, 84, 98, 255)
head = ((xx + .5 - 15) / 3) ** 2 + ((yy + .5 - 12) / 1.6) ** 2 <= 1
img[head] = (255, 214, 140, 255)
halo = np.exp(-(((xx + .5 - 15) / 6) ** 2 + ((yy + .5 - 13) / 5) ** 2))
glowc = np.array([255, 170, 70], float)
a0 = img[..., 3:4] / 255
ha = (halo * 0.55)[..., None] * (1 - a0)
img[..., :3] = img[..., :3] * a0 + glowc * ha
img[..., 3:4] = np.maximum(img[..., 3:4], ha * 255)
base = ((xx + .5 - 9) / 3) ** 2 + ((yy + .5 - 60) / 1.5) ** 2 <= 1
img[base] = (40, 42, 50, 255)
save_sheet([Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')], R('bits/streetlamp.png'))
append_once('sequences/units.yaml', '# np021-lamp', '# np021-lamp\nstreetlamp:\n\tidle:\n\t\tFilename: streetlamp.png\n\t\tOffset: -3,-28\n\t\tZOffset: 0')
append_once('fluent/neon.ftl', 'actor-streetlamp', 'actor-streetlamp-name = Street lamp')
print('part 2 done; lighting.yaml blocks:', len(order))

# normalise whitespace the way the MiniYaml writer does (single blank lines, one trailing newline)
for p in glob.glob(R('rules/*.yaml')) + glob.glob(R('weapons/*.yaml')) + glob.glob(R('sequences/*.yaml')):
    s = open(p).read(); n = re.sub(r'\n{3,}', '\n\n', s).rstrip('\n') + '\n'
    n = re.sub(r'[ \t]+\n', '\n', n)
    if n != s: open(p, 'w').write(n)
