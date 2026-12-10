#!/usr/bin/env python3
"""0.3.0: CITY tile sheets + tileset yaml from art/tmp/tiles (tile_render030.py), and re-tile the existing maps in place:
road edge lines, double-yellow centre lanes, crosswalks at intersections, curbed sidewalks. Actors in map.yaml are untouched."""
import os, sys, struct, random
sys.path.insert(0, os.path.dirname(__file__))
import tiles_iso as T
T.TEMPLATES.clear()
add = T.add
add(255, 't_lot', 4, 'Clear', 'Terrain')
add(10, 't_road', 4, 'Road', 'Road')
add(11, 't_lanex', 2, 'Road', 'Road'); add(12, 't_laney', 2, 'Road', 'Road')
add(13, 't_crossx', 1, 'Road', 'Road'); add(14, 't_crossy', 1, 'Road', 'Road')
for i, d in enumerate('nsew'): add(15 + i, 't_edge' + d, 2, 'Road', 'Road')
add(20, 't_walk', 4, 'Sidewalk', 'Sidewalk')
for i, d in enumerate('nsew'): add(21 + i, 't_curb' + d, 2, 'Sidewalk', 'Sidewalk')
add(30, 't_water', 4, 'Water', 'Canal')
for i, s in enumerate('nsew'): add(31 + i, 't_quay' + s, 2, 'Water', 'Canal')
add(40, 't_bridgex', 1, 'Bridge', 'Bridge'); add(41, 't_bridgey', 1, 'Bridge', 'Bridge')
T.write_tileset()

ROAD = set(range(10, 19)); WALK = set(range(20, 25))
D = {'n': (0, -1), 's': (0, 1), 'w': (-1, 0), 'e': (1, 0)}
def retile(path):
    b = bytearray(open(path, 'rb').read())
    U, V = struct.unpack('<HH', b[1:5]); off = struct.unpack('<I', b[5:9])[0]
    tid = {}
    for u in range(U):
        for v in range(V):
            i = off + 3 * (u * V + v); tid[T.m2c(u, v)] = (struct.unpack('<H', b[i:i + 2])[0], i)
    kind = lambda c: (lambda t: 'road' if t in ROAD else 'walk' if t in WALK else 'bridge' if t in (40, 41) else 'water' if 30 <= t <= 34 else 'lot' if t == 255 else 'edge')(tid[c][0]) if c in tid else 'edge'
    roadish = lambda c: kind(c) in ('road', 'bridge')
    def run(c, dx, dy):
        n = 1
        for s in (1, -1):
            x, y = c
            while roadish((x + s * dx, y + s * dy)) and n < 12: x += s * dx; y += s * dy; n += 1
        return n
    r = random.Random(30); stats = {}
    for c, (t, i) in tid.items():
        k = kind(c); new = None
        if k == 'road':
            x, y = c
            yrun, xrun = run(c, 0, 1), run(c, 1, 0)
            if yrun <= 4 and xrun > 4 and any(run((x + s, y), 0, 1) > 4 for s in (-1, 1)): new = (13, 0)
            elif xrun <= 4 and yrun > 4 and any(run((x, y + s), 1, 0) > 4 for s in (-1, 1)): new = (14, 0)
            else:
                ed = [d for d, (dx, dy) in D.items() if kind((x + dx, y + dy)) in ('walk', 'lot')]
                if ed: new = (15 + 'nsew'.index(ed[0]), r.randint(0, 1))
                elif roadish((x, y - 1)) and roadish((x, y + 1)) and not roadish((x, y - 2)) and not roadish((x, y + 2)) and xrun > 4: new = (11, r.randint(0, 1))
                elif roadish((x - 1, y)) and roadish((x + 1, y)) and not roadish((x - 2, y)) and not roadish((x + 2, y)) and yrun > 4: new = (12, r.randint(0, 1))
                else: new = (10, r.randint(0, 3))
        elif k == 'walk':
            x, y = c
            cd = [d for d, (dx, dy) in D.items() if kind((x + dx, y + dy)) == 'road']
            new = (21 + 'nsew'.index(cd[0]), r.randint(0, 1)) if cd else (20, r.randint(0, 3))
        elif k == 'water' or t in (11, 12):
            continue
        if new:
            b[i:i + 3] = struct.pack('<HB', *new); stats[new[0]] = stats.get(new[0], 0) + 1
    open(path, 'wb').write(bytes(b))
    print(path, sorted(stats.items()))
for m in ('precinct-13', 'grid-lock', 'shellmap'):
    retile(os.path.join(T.OUT, 'maps', m, 'map.bin'))
print('tiles', len(T.TEMPLATES))
