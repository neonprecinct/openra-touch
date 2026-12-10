#!/usr/bin/env python3
"""Night City tileset + skirmish maps for Neon Precinct. All art drawn procedurally here (original)."""
import os, sys, random, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from spec import OUT
from pngmeta import save_sheet
from miniyaml import Node, dump

T = 24; S = 4  # tile px, supersample
BITS = os.path.join(OUT, 'bits')
rng = random.Random(1337)

def canvas(w=1, h=1, col=(0, 0, 0)):
    return Image.new('RGBA', (w * T * S, h * T * S), col + (255,))

def noise(img, amt=10, seed=0):
    a = np.array(img).astype(np.int16)
    r = np.random.RandomState(seed)
    n = r.randint(-amt, amt + 1, size=a.shape[:2])
    for c in range(3): a[..., c] += n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def finish(img):
    w, h = img.size
    return img.resize((w // S, h // S), Image.LANCZOS)

def split(img, w, h):
    return [img.crop((x * T, y * T, (x + 1) * T, (y + 1) * T)) for y in range(h) for x in range(w)]

def puddle(d, w, h, seed, cols=((40, 90, 160), (150, 40, 150))):
    r = random.Random(seed)
    for _ in range(r.randint(0, 2)):
        x = r.randint(0, w); y = r.randint(0, h); rw = r.randint(10, 40); rh = r.randint(5, 14)
        c = r.choice(cols)
        d.ellipse([x - rw, y - rh, x + rw, y + rh], fill=c + (45,))

def lot(seed):
    im = canvas(col=(34, 36, 42)); d = ImageDraw.Draw(im, 'RGBA')
    r = random.Random(seed)
    for _ in range(6):
        x = r.randint(0, 96); y = r.randint(0, 96)
        d.line([x, y, x + r.randint(-30, 30), y + r.randint(-30, 30)], fill=(22, 23, 28, 160), width=2)
    d.rectangle([0, 0, 95, 95], outline=(28, 30, 35, 255), width=2)
    puddle(d, 96, 96, seed)
    return finish(noise(im, 6, seed))

def asphalt(seed, base=(20, 22, 28)):
    im = canvas(col=base); d = ImageDraw.Draw(im, 'RGBA')
    puddle(d, 96, 96, seed + 7, cols=((50, 110, 200), (180, 50, 170), (200, 140, 40)))
    return noise(im, 5, seed)

def road(seed): return finish(asphalt(seed))
def lane(horizontal, seed):
    im = asphalt(seed); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, 96, 48):
        if horizontal: d.rectangle([i + 8, 46, i + 32, 50], fill=(220, 170, 60, 220))
        else: d.rectangle([46, i + 8, 50, i + 32], fill=(220, 170, 60, 220))
    return finish(im)
def crosswalk(horizontal, seed):
    im = asphalt(seed); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(6, 96, 18):
        if horizontal: d.rectangle([i, 10, i + 9, 86], fill=(200, 205, 215, 200))
        else: d.rectangle([10, i, 86, i + 9], fill=(200, 205, 215, 200))
    return finish(im)

def sidewalk(seed):
    im = canvas(col=(50, 52, 60)); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, 96, 24):
        d.line([i, 0, i, 96], fill=(38, 40, 46, 255), width=2); d.line([0, i, 96, i], fill=(38, 40, 46, 255), width=2)
    r = random.Random(seed)
    if r.random() < 0.3:  # street light pool
        d.ellipse([20, 20, 76, 76], fill=(255, 190, 90, 26))
        d.ellipse([44, 44, 52, 52], fill=(255, 220, 150, 255))
    puddle(d, 96, 96, seed)
    return finish(noise(im, 5, seed))

def water(seed):
    im = canvas(col=(6, 12, 26)); d = ImageDraw.Draw(im, 'RGBA')
    r = random.Random(seed)
    for _ in range(9):
        y = r.randint(0, 96); x = r.randint(-20, 96); l = r.randint(12, 40)
        c = r.choice([(60, 140, 255), (220, 60, 220), (255, 170, 60), (90, 220, 255)])
        d.line([x, y, x + l, y], fill=c + (r.randint(40, 110),), width=2)
    return finish(noise(im, 4, seed).filter(ImageFilter.GaussianBlur(0.6)))

def quay(side, seed):
    """sidewalk tile with a railing on the water side (side = n/s/e/w)."""
    im = canvas(col=(50, 52, 60)); d = ImageDraw.Draw(im, 'RGBA')
    for i in range(0, 96, 24):
        d.line([i, 0, i, 96], fill=(38, 40, 46, 255), width=2); d.line([0, i, 96, i], fill=(38, 40, 46, 255), width=2)
    rail = (130, 140, 160, 255); edge = (18, 20, 26, 255)
    if side == 'n': d.rectangle([0, 0, 96, 10], fill=edge); d.line([0, 14, 96, 14], fill=rail, width=3)
    if side == 's': d.rectangle([0, 86, 96, 96], fill=edge); d.line([0, 82, 96, 82], fill=rail, width=3)
    if side == 'w': d.rectangle([0, 0, 10, 96], fill=edge); d.line([14, 0, 14, 96], fill=rail, width=3)
    if side == 'e': d.rectangle([86, 0, 96, 96], fill=edge); d.line([82, 0, 82, 96], fill=rail, width=3)
    for i in range(6, 96, 22):
        if side in 'ns': y = 14 if side == 'n' else 82; d.rectangle([i, y - 4, i + 3, y + 4], fill=rail)
        else: x = 14 if side == 'w' else 82; d.rectangle([x - 4, i, x + 4, i + 3], fill=rail)
    return finish(noise(im, 5, seed))

def bridge(horizontal, seed):
    im = asphalt(seed, (30, 32, 38)); d = ImageDraw.Draw(im, 'RGBA')
    if horizontal:
        d.rectangle([0, 0, 96, 8], fill=(90, 96, 110, 255)); d.rectangle([0, 88, 96, 96], fill=(90, 96, 110, 255))
        for x in range(4, 96, 16): d.ellipse([x, 1, x + 5, 6], fill=(120, 180, 255, 255)); d.ellipse([x, 90, x + 5, 95], fill=(120, 180, 255, 255))
        d.rectangle([8, 46, 32, 50], fill=(220, 170, 60, 220)); d.rectangle([56, 46, 80, 50], fill=(220, 170, 60, 220))
    else:
        d.rectangle([0, 0, 8, 96], fill=(90, 96, 110, 255)); d.rectangle([88, 0, 96, 96], fill=(90, 96, 110, 255))
        for y in range(4, 96, 16): d.ellipse([1, y, 6, y + 5], fill=(120, 180, 255, 255)); d.ellipse([90, y, 95, y + 5], fill=(120, 180, 255, 255))
        d.rectangle([46, 8, 50, 32], fill=(220, 170, 60, 220)); d.rectangle([46, 56, 50, 80], fill=(220, 170, 60, 220))
    return finish(im)

NEON = [(255, 60, 200), (60, 200, 255), (255, 170, 40), (150, 90, 255), (255, 80, 80), (80, 140, 255)]
def building(w, h, seed):
    """Rooftop seen from above with a lit south facade strip (implies height)."""
    r = random.Random(seed)
    W, H = w * T * S, h * T * S
    im = Image.new('RGBA', (W, H), (14, 15, 20, 255)); d = ImageDraw.Draw(im, 'RGBA')
    fac = r.randint(int(H * 0.18), int(H * 0.28))  # facade height in px
    m = 6
    roofc = r.choice([(30, 32, 40), (26, 28, 36), (36, 34, 40), (24, 30, 38)])
    # facade
    d.rectangle([m, H - fac - m, W - m, H - m], fill=(18, 19, 26, 255))
    win = r.choice([(255, 210, 140), (150, 200, 255), (255, 150, 220)])
    for x in range(m + 8, W - m - 8, 14):
        for y in range(H - fac - m + 8, H - m - 6, 12):
            if r.random() < 0.55: d.rectangle([x, y, x + 6, y + 5], fill=win + (r.randint(120, 230),))
    # roof
    d.rectangle([m, m, W - m, H - fac - m], fill=roofc + (255,))
    d.rectangle([m, m, W - m, H - fac - m], outline=(60, 64, 78, 255), width=4)
    # roof clutter: AC units, vents, antennae
    for _ in range(w * h * 2):
        x = r.randint(m + 10, W - m - 40); y = r.randint(m + 10, max(m + 11, H - fac - m - 40))
        s = r.randint(14, 30)
        d.rectangle([x, y, x + s, y + s], fill=(48, 50, 60, 255), outline=(70, 74, 88, 255), width=2)
        d.ellipse([x + 3, y + 3, x + s - 3, y + s - 3], outline=(30, 32, 38, 255), width=2)
    if r.random() < 0.35 and w >= 2 and h >= 2:  # rooftop helipad
        cx, cy = W // 2, (H - fac) // 2; rr = min(W, H - fac) // 4
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(200, 200, 210, 255), width=4)
        d.text((cx - 6, cy - 8), 'H', fill=(200, 200, 210, 255))
    # neon sign on the facade top edge
    c = r.choice(NEON)
    sx = r.randint(m + 8, max(m + 9, W - m - 60)); sw = r.randint(30, min(120, W - 2 * m - 16))
    y0 = H - fac - m - 4
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.rectangle([sx, y0, sx + sw, y0 + 10], fill=c + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(8))
    im = Image.alpha_composite(im, glow); d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([sx, y0, sx + sw, y0 + 8], fill=tuple(min(255, v + 60) for v in c) + (255,))
    # blinking aircraft light
    d.ellipse([W - m - 18, m + 8, W - m - 10, m + 16], fill=(255, 60, 60, 255))
    return noise(im, 4, seed).resize((w * T, h * T), Image.LANCZOS)

# ------------------------------------------------------------------ templates
TEMPLATES = []   # (id, name, w, h, frames(list of images), tiles {index: terrain}, category, pickany)
def add(tid, name, w, h, frames, terrain, cat, pickany=False):
    tiles = terrain if isinstance(terrain, dict) else {i: terrain for i in range(len(frames))}
    TEMPLATES.append((tid, name, w, h, frames, tiles, cat, pickany))

def build_templates():
    add(255, 't_lot', 1, 1, [lot(i) for i in range(4)], 'Clear', 'Terrain', True)
    add(10, 't_road', 1, 1, [road(i) for i in range(4)], 'Road', 'Road', True)
    add(11, 't_laneh', 1, 1, [lane(True, 1)], 'Road', 'Road')
    add(12, 't_lanev', 1, 1, [lane(False, 2)], 'Road', 'Road')
    add(13, 't_crossh', 1, 1, [crosswalk(True, 3)], 'Road', 'Road')
    add(14, 't_crossv', 1, 1, [crosswalk(False, 4)], 'Road', 'Road')
    add(20, 't_walk', 1, 1, [sidewalk(i + 20) for i in range(4)], 'Sidewalk', 'Sidewalk', True)
    add(30, 't_water', 1, 1, [water(i + 30) for i in range(4)], 'Water', 'Canal', True)
    for i, s in enumerate('nsew'):
        add(31 + i, 't_quay' + s, 1, 1, [quay(s, 31 + i)], 'Sidewalk', 'Canal')
    add(40, 't_bridgeh', 1, 1, [bridge(True, 40)], 'Bridge', 'Bridge')
    add(41, 't_bridgev', 1, 1, [bridge(False, 41)], 'Bridge', 'Bridge')
    tid = 50
    for (w, h, n) in ((1, 1, 3), (2, 1, 2), (1, 2, 2), (2, 2, 4), (3, 2, 3), (2, 3, 3), (3, 3, 3), (4, 3, 2), (3, 4, 2), (4, 4, 2)):
        for k in range(n):
            img = building(w, h, tid * 7 + k)
            add(tid, 't_bld%d' % tid, w, h, split(img, w, h), 'Building', 'Buildings')
            tid += 1

TERRAIN = [
 ('Clear', 'Ground', '24262E', True), ('Road', 'Ground', '15171C', True), ('Sidewalk', 'Ground', '3A3C46', True),
 ('Water', 'Water', '0A1E3C', False), ('Bridge', 'Ground, Bridge', '50545E', True), ('Building', 'Ground', '5A5E70', False),
 ('Data', 'Ground', '2C6CB4', True),
]

def write_tileset():
    gen = Node('General', '', [Node('Name', 'tileset-city'), Node('Id', 'CITY'), Node('SheetSize', '1024'),
        Node('EditorTemplateOrder', 'Terrain, Road, Sidewalk, Canal, Bridge, Buildings'), Node('HeightDebugColors', 'AA0000')])
    ter = Node('Terrain')
    for (t, tt, col, sm) in TERRAIN:
        n = Node('TerrainType@' + t, '', [Node('Type', t), Node('TargetTypes', tt), Node('Color', col)])
        if sm: n.children.append(Node('AcceptsSmudgeType', 'Crater, Scorch'))
        if t == 'Water': n.children.append(Node('IsWater', 'true'))
        if t in ('Clear', 'Water', 'Data'): n.children.append(Node('RestrictPlayerColor', 'true'))
        ter.children.append(n)
    tpl = Node('Templates')
    for (tid, name, w, h, frames, tiles, cat, pick) in TEMPLATES:
        save_sheet(frames, os.path.join(BITS, name + '.png'), cols=w if not pick else len(frames))
        n = Node('Template@%d' % tid, '', [Node('Id', str(tid)), Node('Images', name + '.png'), Node('Size', '%d,%d' % (w, h))])
        if pick: n.children.append(Node('PickAny', 'True'))
        n.children.append(Node('Categories', cat))
        n.children.append(Node('Tiles', '', [Node(str(i), t) for i, t in sorted(tiles.items())]))
        tpl.children.append(n)
    open(os.path.join(OUT, 'tilesets', 'city.yaml'), 'w').write(dump([gen, ter, tpl]))

# ------------------------------------------------------------------ maps
BLD = {}  # (w,h) -> list of template ids
def index_buildings():
    for (tid, name, w, h, frames, tiles, cat, pick) in TEMPLATES:
        if cat == 'Buildings': BLD.setdefault((w, h), []).append(tid)

class City:
    def __init__(s, W, H, seed):
        s.W, s.H = W, H; s.r = random.Random(seed)
        s.kind = [['block'] * H for _ in range(W)]
        s.tiles = [[(255, 0)] * H for _ in range(W)]
        s.res = [[(0, 0)] * H for _ in range(W)]
        s.actors = []
    def set(s, x, y, k):
        if 0 <= x < s.W and 0 <= y < s.H: s.kind[x][y] = k
    def get(s, x, y): return s.kind[x][y] if 0 <= x < s.W and 0 <= y < s.H else 'edge'
    def hroad(s, y, x0=0, x1=None):
        for x in range(x0, (x1 if x1 is not None else s.W)):
            for dy in (-1, 0, 1):
                k = s.get(x, y + dy)
                s.set(x, y + dy, 'bridge' if k in ('water', 'bridge') else 'road')
    def vroad(s, x, y0=0, y1=None):
        for y in range(y0, (y1 if y1 is not None else s.H)):
            for dx in (-1, 0, 1):
                k = s.get(x + dx, y)
                s.set(x + dx, y, 'bridge' if k in ('water', 'bridge') else 'road')
    def rect(s, x0, y0, x1, y1, k):
        for x in range(x0, x1):
            for y in range(y0, y1): s.set(x, y, k)
    def sidewalks(s):
        for x in range(s.W):
            for y in range(s.H):
                if s.kind[x][y] == 'block':
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if s.get(x + dx, y + dy) in ('road', 'bridge', 'water'):
                                s.kind[x][y] = 'walk'
    def assign(s):
        r = s.r
        hor = lambda x, y: s.get(x - 1, y) in ('road', 'bridge') and s.get(x + 1, y) in ('road', 'bridge')
        for x in range(s.W):
            for y in range(s.H):
                k = s.kind[x][y]
                if k in ('clear', 'data'): s.tiles[x][y] = (255, r.randint(0, 3))
                elif k == 'walk':
                    nb = [(d, s.get(x + dx, y + dy)) for d, dx, dy in (('n', 0, -1), ('s', 0, 1), ('w', -1, 0), ('e', 1, 0))]
                    wat = [d for d, kk in nb if kk == 'water']
                    if wat: s.tiles[x][y] = (31 + 'nsew'.index(wat[0]), 0)
                    else: s.tiles[x][y] = (20, r.randint(0, 3))
                elif k == 'water': s.tiles[x][y] = (30, r.randint(0, 3))
                elif k == 'bridge':
                    h = s.get(x, y - 1) in ('water', 'bridge', 'walk', 'block') and s.get(x - 1, y) in ('road', 'bridge')
                    s.tiles[x][y] = (40 if (s.get(x - 1, y) in ('road', 'bridge') and s.get(x + 1, y) in ('road', 'bridge')) else 41, 0)
                elif k == 'road':
                    up = s.get(x, y - 1); dn = s.get(x, y + 1); lf = s.get(x - 1, y); rt = s.get(x + 1, y)
                    vert_center = up in ('road', 'bridge') and dn in ('road', 'bridge') and lf in ('road', 'bridge') and rt in ('road', 'bridge')
                    # lane markings on the middle row/column of 3-wide roads
                    if up in ('road', 'bridge') and dn in ('road', 'bridge') and lf not in ('road', 'bridge') and rt not in ('road', 'bridge'):
                        s.tiles[x][y] = (12, 0)
                    elif lf in ('road', 'bridge') and rt in ('road', 'bridge') and up not in ('road', 'bridge') and dn not in ('road', 'bridge'):
                        s.tiles[x][y] = (11, 0)
                    else: s.tiles[x][y] = (10, r.randint(0, 3))
        # lane middles: mark centre lines precisely
        for x in range(s.W):
            for y in range(s.H):
                if s.kind[x][y] != 'road': continue
                hrow = all(s.get(x, y + d) == 'road' for d in (-1, 1)) and s.get(x, y - 2) not in ('road', 'bridge') and s.get(x, y + 2) not in ('road', 'bridge')
                vcol = all(s.get(x + d, y) == 'road' for d in (-1, 1)) and s.get(x - 2, y) not in ('road', 'bridge') and s.get(x + 2, y) not in ('road', 'bridge')
                if hrow and not vcol: s.tiles[x][y] = (11, 0)
                elif vcol and not hrow: s.tiles[x][y] = (12, 0)
                elif not hrow and not vcol: pass
        # crosswalks: road cells next to an intersection
        for x in range(s.W):
            for y in range(s.H):
                if s.kind[x][y] != 'road' or s.tiles[x][y][0] not in (11, 12, 10): continue
        # buildings
        s.pack_buildings()
    def pack_buildings(s):
        r = s.r
        sizes = sorted(BLD.keys(), key=lambda wh: -wh[0] * wh[1])
        used = [[False] * s.H for _ in range(s.W)]
        for x in range(s.W):
            for y in range(s.H):
                if s.kind[x][y] != 'block' or used[x][y]: continue
                cands = [wh for wh in sizes if all(0 <= x + i < s.W and 0 <= y + j < s.H and s.kind[x + i][y + j] == 'block' and not used[x + i][y + j]
                                                   for i in range(wh[0]) for j in range(wh[1]))]
                big = [c for c in cands if c[0] * c[1] >= 4]
                wh = r.choice(big[:4]) if big else cands[0]
                tid = r.choice(BLD[wh])
                for i in range(wh[0]):
                    for j in range(wh[1]):
                        used[x + i][y + j] = True
                        s.tiles[x + i][y + j] = (tid, j * wh[0] + i)
    def data_field(s, cx, cy, rad=3):
        for x in range(cx - rad, cx + rad + 1):
            for y in range(cy - rad, cy + rad + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad + 1 and s.get(x, y) in ('clear', 'data', 'road', 'walk') and (x, y) != (cx, cy):
                    if s.kind[x][y] in ('clear', 'data'): s.kind[x][y] = 'data'
                    s.res[x][y] = (1, s.r.randint(6, 11))
        s.actors.append(('dterm', cx, cy))
        s.kind[cx][cy] = 'clear'
    def save(s, folder, title, players, bounds_pad=1, shell=None):
        os.makedirs(folder, exist_ok=True)
        b = bytearray([2]) + struct.pack('<HH', s.W, s.H) + struct.pack('<III', 17, 0, 3 * s.W * s.H + 17)
        for x in range(s.W):
            for y in range(s.H):
                t, i = s.tiles[x][y]; b += struct.pack('<HB', t, i)
        for x in range(s.W):
            for y in range(s.H):
                t, i = s.res[x][y]; b += struct.pack('<BB', t, i)
        open(os.path.join(folder, 'map.bin'), 'wb').write(bytes(b))
        pl = [Node('PlayerReference@Neutral', '', [Node('Name', 'Neutral'), Node('OwnsWorld', 'True'), Node('NonCombatant', 'True'), Node('Faction', 'police')])]
        for i in range(len(players)):
            pl.append(Node('PlayerReference@Multi%d' % i, '', [Node('Name', 'Multi%d' % i), Node('Playable', 'True'), Node('Faction', 'Random')]))
        acts = []
        if shell:
            pl = [pl[0]]
            for nm, fac, enemy in (('Police', 'police', 'Hackers'), ('Hackers', 'hackers', 'Police')):
                pl.append(Node('PlayerReference@' + nm, '', [Node('Name', nm), Node('Faction', fac), Node('Color', '2E7BFF' if fac == 'police' else 'FF2FD0'), Node('Enemies', enemy)]))
            for n, (a, o, x, y) in enumerate(shell):
                acts.append(Node('Shell%d: %s' % (n, a), '', [Node('Owner', o), Node('Location', '%d,%d' % (x, y))]))
        for n, (x, y) in enumerate(players):
            acts.append(Node('Spawn%d: mpspawn' % n, '', [Node('Owner', 'Neutral'), Node('Location', '%d,%d' % (x, y))]))
        for n, (a, x, y) in enumerate(s.actors):
            acts.append(Node('Terminal%d: %s' % (n, a), '', [Node('Owner', 'Neutral'), Node('Location', '%d,%d' % (x, y))]))
        # MiniYaml actor keys "Name: type"
        lines = ['MapFormat: 12', '', 'RequiresMod: neonprecinct', '', 'Title: ' + title, '', 'Author: Neon Precinct team', '',
                 'Tileset: CITY', '', 'MapSize: %d,%d' % (s.W, s.H), '', 'Bounds: %d,%d,%d,%d' % (bounds_pad, bounds_pad, s.W - 2 * bounds_pad, s.H - 2 * bounds_pad), '',
                 'Visibility: ' + ('Shellmap' if shell else 'Lobby'), '', 'Categories: ' + ('Shellmap' if shell else 'Conquest'), '', 'Players:']
        for p in pl:
            lines.append('\t' + p.key + ':')
            for c in p.children: lines.append('\t\t%s: %s' % (c.key, c.value))
        lines += ['', 'Actors:']
        for a in acts:
            k, v = a.key.split(': ')
            lines.append('\t%s: %s' % (k, v))
            for c in a.children: lines.append('\t\t%s: %s' % (c.key, c.value))
        open(os.path.join(folder, 'map.yaml'), 'w').write('\n'.join(lines) + '\n')
        # preview
        cols = {'block': (90, 94, 112), 'walk': (58, 60, 70), 'road': (21, 23, 28), 'bridge': (80, 84, 94), 'water': (10, 30, 60), 'clear': (36, 38, 46), 'data': (44, 108, 180)}
        im = Image.new('RGB', (s.W, s.H))
        for x in range(s.W):
            for y in range(s.H): im.putpixel((x, y), cols.get(s.kind[x][y], (0, 0, 0)))
        im.save(os.path.join(folder, 'map.png'))

def map_2p():
    W = H = 66
    c = City(W, H, 21)
    # canal across the middle (diagonal-free, horizontal), 3 wide
    c.rect(0, 31, W, 35, 'water')
    for y in (8, 20, 46, 58): c.hroad(y)
    for x in (9, 24, 41, 56): c.vroad(x)
    c.hroad(28); c.hroad(38)
    # bridges cross the canal where vertical roads meet it (vroad already converts water to bridge)
    c.sidewalks()
    # base lots (opposite corners) and central plaza
    c.rect(2, 2, 20, 18, 'clear'); c.rect(W - 20, H - 18, W - 2, H - 2, 'clear')
    c.rect(27, 23, 39, 27, 'clear'); c.rect(27, 39, 39, 43, 'clear')
    c.rect(44, 3, 54, 15, 'clear'); c.rect(12, H - 15, 22, H - 3, 'clear')
    c.data_field(14, 13); c.data_field(W - 15, H - 14)
    c.data_field(48, 9); c.data_field(17, H - 10)
    c.data_field(33, 25, 2); c.data_field(32, 41, 2)
    c.assign()
    c.save(os.path.join(OUT, 'maps', 'precinct-13'), 'Precinct 13', [(8, 8), (W - 9, H - 9)])

def map_4p():
    W = H = 96
    c = City(W, H, 44)
    c.rect(0, 46, W, 50, 'water'); c.rect(46, 0, 50, 46, 'water'); c.rect(46, 50, 50, H, 'water')
    for y in (10, 26, 38, 58, 70, 86): c.hroad(y)
    for x in (10, 26, 38, 58, 70, 86): c.vroad(x)
    c.hroad(43); c.hroad(53); c.vroad(43); c.vroad(53)
    c.sidewalks()
    for (x0, y0) in ((2, 2), (W - 22, 2), (2, H - 22), (W - 22, H - 22)):
        c.rect(x0, y0, x0 + 20, y0 + 20, 'clear')
    c.rect(40, 40, 46, 46, 'clear'); c.rect(50, 40, 56, 46, 'clear'); c.rect(40, 50, 46, 56, 'clear'); c.rect(50, 50, 56, 56, 'clear')
    for (x, y) in ((17, 17), (W - 18, 17), (17, H - 18), (W - 18, H - 18)): c.data_field(x, y)
    for (x, y) in ((31, 31), (W - 32, 31), (31, H - 32), (W - 32, H - 32)):
        c.rect(x - 3, y - 3, x + 4, y + 4, 'clear'); c.data_field(x, y, 2)
    for (x, y) in ((42, 42), (53, 42), (42, 53), (53, 53)): c.data_field(x, y, 2)
    c.assign()
    c.save(os.path.join(OUT, 'maps', 'grid-lock'), 'Grid Lock', [(8, 8), (W - 9, 8), (8, H - 9), (W - 9, H - 9)])

def map_shell():
    W, H = 50, 40
    c = City(W, H, 7)
    c.rect(0, 19, W, 22, 'water')
    for y in (6, 14, 27, 34): c.hroad(y)
    for x in (8, 25, 42): c.vroad(x)
    c.sidewalks()
    c.rect(11, 2, 23, 12, 'clear'); c.rect(27, 24, 40, 33, 'clear')
    c.data_field(30, 9, 2); c.data_field(18, 30, 2)
    c.assign()
    sh = [('phq', 'Police', 13, 3), ('psub', 'Police', 17, 3), ('pbar', 'Police', 20, 3), ('pturret', 'Police', 15, 9), ('pturret', 'Police', 24, 12),
          ('swat', 'Police', 20, 16), ('swat', 'Police', 26, 17), ('intc', 'Police', 30, 16), ('riot', 'Police', 23, 16), ('riot', 'Police', 24, 17),
          ('hhq', 'Hackers', 34, 29), ('hgen', 'Hackers', 30, 30), ('hsafe', 'Hackers', 37, 25), ('hturret', 'Hackers', 31, 25), ('hturret', 'Hackers', 24, 24),
          ('spider', 'Hackers', 24, 23), ('hcar', 'Hackers', 28, 23), ('bike', 'Hackers', 20, 24), ('hkr', 'Hackers', 26, 25), ('cyb', 'Hackers', 27, 25)]
    c.save(os.path.join(OUT, 'maps', 'shellmap'), 'Neon Precinct Shellmap', [], shell=sh)

if __name__ == '__main__':
    build_templates(); write_tileset(); index_buildings()
    map_2p(); map_4p(); map_shell()
    print('tileset templates:', len(TEMPLATES))
