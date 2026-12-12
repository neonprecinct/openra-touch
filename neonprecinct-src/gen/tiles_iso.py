#!/usr/bin/env python3
"""Neon Precinct CITY tileset (TS-style isometric, 48x24 diamonds rendered in Blender by art/tile_render.py) and maps."""
import os, sys, random, struct
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, '/workspace/cyber-rts/art')
from spec import OUT
from pngmeta import save_sheet
from miniyaml import Node, dump
import manifest as A
BITS = os.path.join(OUT, 'bits')
RAW = '/workspace/cyber-rts/art/tmp/tiles'

YY, XX = np.mgrid[0:24, 0:48]
MASK = (np.abs(XX + 0.5 - 24) / 24 + np.abs(YY + 0.5 - 12) / 12) <= 1.0 + 1 / 24
def diamond(path):
    a = np.array(Image.open(path).convert('RGBA').resize((48, 24), Image.LANCZOS))
    a[..., 3] = np.where(MASK, 255, 0); a[..., :3] = np.where(MASK[..., None], a[..., :3], 0)
    return Image.fromarray(a)

TEMPLATES = []
def add(tid, name, n, terrain, cat):
    frames = [diamond(os.path.join(RAW, '%s_%d.png' % (name, i))) for i in range(n)]
    TEMPLATES.append((tid, name, frames, terrain, cat, n > 1))
def build_templates():
    add(255, 't_lot', 4, 'Clear', 'Terrain')
    add(10, 't_road', 4, 'Road', 'Road')
    add(11, 't_lanex', 1, 'Road', 'Road'); add(12, 't_laney', 1, 'Road', 'Road')
    add(13, 't_crossx', 1, 'Road', 'Road'); add(14, 't_crossy', 1, 'Road', 'Road')
    add(20, 't_walk', 4, 'Sidewalk', 'Sidewalk')
    add(30, 't_water', 4, 'Water', 'Canal')
    for i, s in enumerate('nsew'): add(31 + i, 't_quay' + s, 2, 'Water', 'Canal')
    add(40, 't_bridgex', 1, 'Bridge', 'Bridge'); add(41, 't_bridgey', 1, 'Bridge', 'Bridge')

TERRAIN = [
 ('Clear', 'Ground', '24262E', True), ('Road', 'Ground', '15171C', True), ('Sidewalk', 'Ground', '3A3C46', True),
 ('Water', 'Water', '0A1E3C', False), ('Bridge', 'Ground, Bridge', '50545E', True), ('Building', 'Ground', '5A5E70', False),
 ('Data', 'Ground', '2C6CB4', True),
]
def write_tileset():
    gen = Node('General', '', [Node('Name', 'tileset-city'), Node('Id', 'CITY'), Node('TileSize', '48, 24'), Node('SheetSize', '2048'),
        Node('EditorTemplateOrder', 'Terrain, Road, Sidewalk, Canal, Bridge'), Node('HeightDebugColors', 'AA0000')])
    ter = Node('Terrain')
    for (t, tt, col, sm) in TERRAIN:
        n = Node('TerrainType@' + t, '', [Node('Type', t), Node('TargetTypes', tt), Node('Color', col)])
        if sm: n.children.append(Node('AcceptsSmudgeType', 'Crater, Scorch'))
        if t == 'Water': n.children.append(Node('IsWater', 'true'))
        if t in ('Clear', 'Water', 'Data'): n.children.append(Node('RestrictPlayerColor', 'true'))
        ter.children.append(n)
    tpl = Node('Templates')
    for (tid, name, frames, terrain, cat, pick) in TEMPLATES:
        save_sheet(frames, os.path.join(BITS, name + '.png'), cols=len(frames))
        n = Node('Template@%d' % tid, '', [Node('Id', str(tid)), Node('Images', name + '.png'), Node('Size', '1,1')])
        if pick: n.children.append(Node('PickAny', 'True'))
        n.children.append(Node('Categories', cat))
        n.children.append(Node('Tiles', '', [Node(str(i), terrain) for i in range(len(frames))]))
        tpl.children.append(n)
    open(os.path.join(OUT, 'tilesets', 'city.yaml'), 'w').write(dump([gen, ter, tpl]))

# ------------------------------------------------------------------ maps (designed in cell coordinates)
def c2m(x, y):
    v = x + y; u = (v - (v & 1)) // 2 - y; return u, v
def m2c(u, v):
    y = (v - (v & 1)) // 2 - u; return v - y, y
CITY_SIZES = {}
for cid, (w, h, ht) in A.CITY.items(): CITY_SIZES.setdefault((w, h), []).append(cid)
ROADISH = ('road', 'bridge')

class City:
    def __init__(s, U, V, seed):
        s.U, s.V = U, V; s.r = random.Random(seed)
        s.kind = {}; s.res = {}; s.tile = {}; s.actors = []
        for u in range(U):
            for v in range(V): s.kind[m2c(u, v)] = 'block'
        s.cx, s.cy = m2c(U // 2, V // 2)
    def inb(s, x, y, pad=0):
        u, v = c2m(x, y); return pad <= u < s.U - pad and 2 * pad <= v < s.V - 2 * pad
    def get(s, x, y): return s.kind.get((x, y), 'edge')
    def set(s, x, y, k):
        if (x, y) in s.kind: s.kind[(x, y)] = k
    def cells(s): return list(s.kind.keys())
    def road_x(s, y):   # along cell x at row y (3 wide)
        for (x, yy) in s.cells():
            if abs(yy - y) <= 1: s.set(x, yy, 'bridge' if s.get(x, yy) in ('water', 'bridge') else 'road')
    def road_y(s, x):
        for (xx, y) in s.cells():
            if abs(xx - x) <= 1: s.set(xx, y, 'bridge' if s.get(xx, y) in ('water', 'bridge') else 'road')
    def canal_x(s, y, half=2):
        for (x, yy) in s.cells():
            if abs(yy - y) <= half: s.set(x, yy, 'water')
    def canal_y(s, x, half=2):
        for (xx, y) in s.cells():
            if abs(xx - x) <= half: s.set(xx, y, 'water')
    def disc(s, x0, y0, rad, k):
        for (x, y) in s.cells():
            if (x - x0) ** 2 + (y - y0) ** 2 <= rad * rad and s.get(x, y) not in ('water', 'bridge'): s.set(x, y, k)
    def sidewalks(s):
        for (x, y) in s.cells():
            if s.kind[(x, y)] in ('block', 'clear'):
                if any(s.get(x + dx, y + dy) in ('road', 'bridge', 'water') for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    s.kind[(x, y)] = 'walk'
    def data_field(s, x0, y0, rad=3):
        for (x, y) in s.cells():
            d2 = (x - x0) ** 2 + (y - y0) ** 2
            if d2 <= rad * rad + 1 and (x, y) != (x0, y0) and s.get(x, y) in ('clear', 'walk', 'road', 'block'):
                if s.kind[(x, y)] == 'block': s.kind[(x, y)] = 'clear'
                s.res[(x, y)] = (1, s.r.randint(6, 11))
        s.set(x0, y0, 'clear'); s.actors.append(('dterm', 'Neutral', x0, y0))
    def assign(s):
        r = s.r
        for (x, y), k in s.kind.items():
            if k in ('clear', 'block', 'edge'): s.tile[(x, y)] = (255, r.randint(0, 3))
            elif k == 'walk': s.tile[(x, y)] = (20, r.randint(0, 3))
            elif k == 'water':
                side = [d for d, dx, dy in (('n', 0, -1), ('s', 0, 1), ('w', -1, 0), ('e', 1, 0)) if s.get(x + dx, y + dy) not in ('water', 'bridge', 'edge')]
                s.tile[(x, y)] = ((31 + 'nsew'.index(side[0]), r.randint(0, 1)) if side else (30, r.randint(0, 3)))
            elif k == 'bridge':
                alongx = s.get(x - 1, y) in ROADISH and s.get(x + 1, y) in ROADISH and not (s.get(x, y - 1) in ROADISH and s.get(x, y + 1) in ROADISH)
                s.tile[(x, y)] = (40 if alongx else 41, 0)
            elif k == 'road':
                rx = s.get(x - 1, y) in ROADISH and s.get(x + 1, y) in ROADISH
                ry = s.get(x, y - 1) in ROADISH and s.get(x, y + 1) in ROADISH
                cx_line = s.get(x, y - 1) in ROADISH and s.get(x, y + 1) in ROADISH and s.get(x, y - 2) not in ROADISH and s.get(x, y + 2) not in ROADISH
                cy_line = s.get(x - 1, y) in ROADISH and s.get(x + 1, y) in ROADISH and s.get(x - 2, y) not in ROADISH and s.get(x + 2, y) not in ROADISH
                if cx_line and not cy_line and rx: s.tile[(x, y)] = (11, 0)
                elif cy_line and not cx_line and ry: s.tile[(x, y)] = (12, 0)
                else: s.tile[(x, y)] = (10, r.randint(0, 3))
        # crosswalks next to intersections
        for (x, y), k in s.kind.items():
            if k != 'road' or s.tile[(x, y)][0] not in (10, 11, 12): continue
            if s.get(x - 2, y) == 'road' and s.get(x + 2, y) == 'road' and s.get(x, y - 2) in ('walk',) and s.get(x, y + 3) == 'road' and s.get(x, y + 1) == 'road':
                pass
        s.pack_buildings()
    def pack_buildings(s):
        r = s.r
        sizes = sorted(CITY_SIZES.keys(), key=lambda wh: -wh[0] * wh[1])
        used = set()
        for (x, y) in sorted(s.kind.keys()):
            if s.kind[(x, y)] != 'block' or (x, y) in used: continue
            ok = lambda wh: all(s.get(x + i, y + j) == 'block' and (x + i, y + j) not in used and s.inb(x + i, y + j, 2) for i in range(wh[0]) for j in range(wh[1]))
            cands = [wh for wh in sizes if ok(wh)]
            if not cands: continue
            big = [c for c in cands if c[0] * c[1] >= 4]
            wh = r.choice(big[:4]) if big and r.random() < 0.85 else cands[-1]
            for i in range(wh[0]):
                for j in range(wh[1]): used.add((x + i, y + j))
            s.actors.append((r.choice(CITY_SIZES[wh]), 'Neutral', x, y))
    def save(s, folder, title, spawns, shell=None):
        os.makedirs(folder, exist_ok=True)
        U, V = s.U, s.V
        b = bytearray([2]) + struct.pack('<HH', U, V) + struct.pack('<III', 17, 0, 3 * U * V + 17)
        for u in range(U):
            for v in range(V):
                t, i = s.tile[m2c(u, v)]; b += struct.pack('<HB', t, i)
        for u in range(U):
            for v in range(V):
                t, i = s.res.get(m2c(u, v), (0, 0)); b += struct.pack('<BB', t, i)
        open(os.path.join(folder, 'map.bin'), 'wb').write(bytes(b))
        lines = ['MapFormat: 12', '', 'RequiresMod: neonprecinct', '', 'Title: ' + title, '', 'Author: Neon Precinct team', '',
                 'Tileset: CITY', '', 'MapSize: %d,%d' % (U, V), '', 'Bounds: 2,4,%d,%d' % (U - 4, V - 8), '',
                 'Visibility: ' + ('Shellmap' if shell else 'Lobby'), '', 'Categories: ' + ('Shellmap' if shell else 'Conquest'), '', 'Players:',
                 '\tPlayerReference@Neutral:', '\t\tName: Neutral', '\t\tOwnsWorld: True', '\t\tNonCombatant: True', '\t\tFaction: police']
        acts = []
        if shell:
            for nm, fac, enemy, col in (('Police', 'police', 'Hackers', '2E7BFF'), ('Hackers', 'hackers', 'Police', 'FF2FD0')):
                lines += ['\tPlayerReference@' + nm + ':', '\t\tName: ' + nm, '\t\tFaction: ' + fac, '\t\tColor: ' + col, '\t\tEnemies: ' + enemy]
            acts += shell
        else:
            for i in range(len(spawns)):
                lines += ['\tPlayerReference@Multi%d:' % i, '\t\tName: Multi%d' % i, '\t\tPlayable: True', '\t\tFaction: Random']
            acts += [('mpspawn', 'Neutral', x, y) for (x, y) in spawns]
        acts += s.actors
        lines += ['', 'Actors:']
        for n, (a, o, x, y) in enumerate(acts):
            lines += ['\tActor%d: %s' % (n, a), '\t\tOwner: ' + o, '\t\tLocation: %d,%d' % (x, y)]
        open(os.path.join(folder, 'map.yaml'), 'w').write('\n'.join(lines) + '\n')
        cols = {'block': (90, 94, 112), 'walk': (58, 60, 70), 'road': (21, 23, 28), 'bridge': (80, 84, 94), 'water': (10, 30, 60), 'clear': (36, 38, 46)}
        im = Image.new('RGB', (U * 2, V))
        for u in range(U):
            for v in range(V):
                c = m2c(u, v); col = (44, 108, 180) if c in s.res else cols.get(s.kind[c], (0, 0, 0))
                px = 2 * u + (v & 1)
                for dx in (0, 1):
                    if px + dx < U * 2: im.putpixel((px + dx, v), col)
        im.resize((U * 2, V)).save(os.path.join(folder, 'map.png'))

def grid(c, period=12, off=6):
    xs = sorted({x for (x, y) in c.cells()}); ys = sorted({y for (x, y) in c.cells()})
    for x in xs:
        if (x - c.cx) % period == off: c.road_y(x)
    for y in ys:
        if (y - c.cy) % period == off: c.road_x(y)

def base(c, u, v, rad=8):
    x, y = m2c(u, v); c.disc(x, y, rad, 'clear'); return (x, y)
def mirror(c, x, y): return (2 * c.cx - x, 2 * c.cy - y)

def map_2p():
    c = City(72, 144, 21)
    c.canal_y(c.cx, 2)
    grid(c)
    s1 = base(c, 12, 26); s2 = mirror(c, *s1)
    c.disc(s2[0], s2[1], 8, 'clear')
    c.sidewalks()
    for (dx, dy, rad) in ((5, 5, 3), (-14, 10, 2), (12, -16, 2)):
        p = (s1[0] + dx, s1[1] + dy); q = mirror(c, *p)
        c.disc(p[0], p[1], rad + 1, 'clear'); c.disc(q[0], q[1], rad + 1, 'clear')
        c.data_field(p[0], p[1], rad); c.data_field(q[0], q[1], rad)
    c.assign()
    c.save(os.path.join(OUT, 'maps', 'precinct-13'), 'Precinct 13', [s1, s2])

def map_4p():
    c = City(100, 200, 44)
    c.canal_x(c.cy, 2); c.canal_y(c.cx, 2)
    grid(c, 14, 7)
    sp = [base(c, 50, 22), base(c, 90, 100), base(c, 50, 178), base(c, 9, 100)]
    for (x, y) in sp:
        c.disc(x, y, 8, 'clear')
    c.sidewalks()
    for (x, y) in sp:
        vx, vy = c.cx - x, c.cy - y; n = max(1, (vx * vx + vy * vy) ** 0.5)
        p = (int(x + vx / n * 6), int(y + vy / n * 6)); c.disc(p[0], p[1], 4, 'clear'); c.data_field(p[0], p[1], 3)
        q = (int(x + vx / n * 20 + vy / n * 8), int(y + vy / n * 20 - vx / n * 8)); c.disc(q[0], q[1], 3, 'clear'); c.data_field(q[0], q[1], 2)
    c.assign()
    c.save(os.path.join(OUT, 'maps', 'grid-lock'), 'Grid Lock', sp)

def map_shell():
    c = City(44, 88, 7)
    c.canal_y(c.cx, 2)
    grid(c, 12, 6)
    a = (c.cx - 9, c.cy - 2); b = (c.cx + 8, c.cy + 2)
    c.disc(a[0], a[1], 6, 'clear'); c.disc(b[0], b[1], 6, 'clear')
    c.sidewalks()
    c.data_field(a[0] - 3, a[1] + 6, 2); c.data_field(b[0] + 3, b[1] - 6, 2)
    c.assign()
    P, H = 'Police', 'Hackers'
    ax, ay = a; bx, by = b
    sh = [('phq', P, ax - 4, ay - 4), ('psub', P, ax, ay - 5), ('pbar', P, ax - 4, ay), ('ptower', P, ax + 1, ay - 2), ('pturret', P, ax + 3, ay + 1),
          ('swat', P, ax + 5, ay - 1), ('swat', P, ax + 5, ay + 2), ('intc', P, ax + 4, ay + 4), ('riot', P, ax + 3, ay + 3), ('riot', P, ax + 2, ay + 4),
          ('hhq', H, bx + 2, by + 2), ('hgen', H, bx - 1, by + 3), ('hsafe', H, bx + 3, by - 1), ('hsig', H, bx - 1, by - 1), ('hturret', H, bx - 3, by + 1),
          ('spider', H, bx - 5, by), ('hcar', H, bx - 5, by - 3), ('bike', H, bx - 4, by - 4), ('hkr', H, bx - 3, by - 2), ('cyb', H, bx - 2, by - 3)]
    c.save(os.path.join(OUT, 'maps', 'shellmap'), 'Neon Precinct Shellmap', [], shell=sh)

if __name__ == '__main__':
    build_templates(); write_tileset()
    map_2p(); map_4p(); map_shell()
    print('tileset templates:', len(TEMPLATES))
