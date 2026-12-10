# blender -b -P tile_render.py : renders Neon Precinct CITY terrain tiles (1 cell each) with the iso camera.
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import blib as B
OUT = os.path.join(os.path.dirname(__file__), 'tmp', 'tiles'); os.makedirs(OUT, exist_ok=True)
B.reset()
bpy.data.objects['ground'].hide_render = True
sc = bpy.context.scene; sc.cycles.samples = 32
bpy.data.lights['sun'].energy = 1.6
B.camera_iso(48, 24, ss=4)
M = B.std_mats()
asphalt = B.mat('asphalt', (0.018, 0.019, 0.024), 0.0, 0.75)
conc = B.mat('conc2', (0.07, 0.072, 0.08), 0.0, 0.85)
paver = B.mat('paver', (0.11, 0.112, 0.125), 0.0, 0.8)
crack = B.mat('crack', (0.01, 0.01, 0.012), 0.0, 1.0)
waterm = B.mat('waterm', (0.004, 0.012, 0.03), 0.2, 0.05)
lane = B.mat('lane', (0.9, 0.55, 0.08), 0, 0.5, emit=(1, 0.5, 0.05), estr=0.6)
zebra = B.mat('zebra', (0.55, 0.56, 0.6), 0, 0.6)
refl_m = B.mat('reflm', (0.6, 0.05, 0.6), 0, 0.2, emit=(0.9, 0.08, 0.9), estr=1.2)
refl_c = B.mat('reflc', (0.05, 0.4, 0.7), 0, 0.2, emit=(0.08, 0.6, 1.0), estr=1.2)
oil = B.mat('oil', (0.008, 0.008, 0.01), 0.3, 0.2)
# 0.2.1 procedural surfaces (see btex.py)
import btex
btex.asphalt(asphalt, (0.018, 0.019, 0.024))
btex.weathered_concrete(conc, (0.07, 0.072, 0.08), 0.85)
btex.paver(paver, (0.11, 0.112, 0.125))
btex.water(waterm, (0.004, 0.012, 0.03))
btex.worn_paint(lane, (0.9, 0.55, 0.08), (0.018, 0.019, 0.024))
btex.worn_paint(zebra, (0.55, 0.56, 0.6), (0.018, 0.019, 0.024))
JOBS = []

def cell():
    B.clear_models()
    m = B.Model(); m.root.rotation_euler = (0, 0, math.radians(-45)); return m
def P(cx, cy, z=0.0):  # cell coords -> model coords (cell +y is model -y)
    return (cx, -cy, z)
def plane(m, mat, z=0.0, s=1.0):
    m.box((0, 0, z - 0.02), (s, s, 0.04), mat, 0)
def bx(m, c, s, mat): m.box(P(*c), (s[0], s[1], s[2]), mat, 0)
def render(name, i):
    B.render_to(os.path.join(OUT, '%s_%d.png' % (name, i)))

def scatter(m, r, mat, n, size=0.03, z=0.002):
    for _ in range(n):
        bx(m, (r.uniform(-0.45, 0.45), r.uniform(-0.45, 0.45), z), (r.uniform(size * 0.5, size * 2), r.uniform(size * 0.3, size), 0.003), mat)

def lot(i):
    r = random.Random(100 + i); m = cell(); plane(m, conc)
    for _ in range(3):
        bx(m, (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 0.001), (r.uniform(0.2, 0.5), 0.012, 0.003), crack)
    if i % 2 == 0: bx(m, (r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), 0.001), (0.3, 0.2, 0.003), oil)
    if i == 3: bx(m, (-0.15, 0.12, 0.0015), (0.12, 0.07, 0.003), refl_m)
    render('t_lot', i)
def road(i, kind=None):
    r = random.Random(200 + i); m = cell(); plane(m, asphalt)
    scatter(m, r, crack, 5, 0.04)
    if kind is None and i == 2: m.cyl(P(0.1, 0.1, 0.002), 0.12, 0.004, M['steel'], verts=16)
    if kind is None and i == 3: bx(m, (-0.1, 0.15, 0.0015), (0.2, 0.12, 0.003), refl_c)
    if kind == 'lanex':
        for k in (-0.3, 0.2): bx(m, (k, 0, 0.002), (0.3, 0.05, 0.003), lane)
    if kind == 'laney':
        for k in (-0.3, 0.2): bx(m, (0, k, 0.002), (0.05, 0.3, 0.003), lane)
    if kind == 'crossx':
        for k in range(5): bx(m, (0, -0.4 + k * 0.2, 0.002), (0.8, 0.09, 0.003), zebra)
    if kind == 'crossy':
        for k in range(5): bx(m, (-0.4 + k * 0.2, 0, 0.002), (0.09, 0.8, 0.003), zebra)
    render({None: 't_road', 'lanex': 't_lanex', 'laney': 't_laney', 'crossx': 't_crossx', 'crossy': 't_crossy'}[kind], i)
def walk(i):
    r = random.Random(300 + i); m = cell(); plane(m, paver, 0.03)
    for k in range(-2, 3):
        bx(m, (k * 0.2 + 0.1, 0, 0.031), (0.012, 1.0, 0.003), conc)
        bx(m, (0, k * 0.2 + 0.1, 0.031), (1.0, 0.012, 0.003), conc)
    if i == 2: m.cyl(P(0.25, -0.25, 0.25), 0.02, 0.5, M['steel'], verts=6); m.sphere(P(0.25, -0.25, 0.5), 0.04, M['amber'], seg=6)
    if i == 3: bx(m, (-0.2, 0.2, 0.08), (0.12, 0.12, 0.1), M['dark'])
    render('t_walk', i)
def water(i, quay=None):
    r = random.Random(400 + i); m = cell(); plane(m, waterm, -0.03)
    for _ in range(4):
        mt = refl_m if r.random() < 0.5 else refl_c
        bx(m, (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), -0.028), (r.uniform(0.05, 0.25), 0.012, 0.002), mt)
    if quay:
        d = {'n': (0, -0.42), 's': (0, 0.42), 'w': (-0.42, 0), 'e': (0.42, 0)}[quay]
        sz = (1.0, 0.16) if quay in 'ns' else (0.16, 1.0)
        bx(m, (d[0], d[1], 0.0), (sz[0], sz[1], 0.08), paver)
        dd = (d[0] * 0.78, d[1] * 0.78) if True else d
        bx(m, (dd[0], dd[1], -0.01), ((1.0 if quay in 'ns' else 0.01), (0.01 if quay in 'ns' else 1.0), 0.02), M['cyan'] if i % 2 else M['magenta'])
    render('t_water' if not quay else 't_quay' + quay, i)
def bridge(axis):
    m = cell(); plane(m, waterm, -0.03)
    bx(m, (0, 0, 0.0), (1.02, 0.84, 0.06) if axis == 'x' else (0.84, 1.02, 0.06), conc)
    for s in (-1, 1):
        if axis == 'x':
            bx(m, (0, s * 0.43, 0.08), (1.02, 0.03, 0.1), M['steel']); bx(m, (0, s * 0.43, 0.13), (1.02, 0.012, 0.012), M['cyan'])
        else:
            bx(m, (s * 0.43, 0, 0.08), (0.03, 1.02, 0.1), M['steel']); bx(m, (s * 0.43, 0, 0.13), (0.012, 1.02, 0.012), M['cyan'])
    if axis == 'x':
        for k in (-0.3, 0.2): bx(m, (k, 0, 0.032), (0.3, 0.04, 0.003), lane)
    else:
        for k in (-0.3, 0.2): bx(m, (0, k, 0.032), (0.04, 0.3, 0.003), lane)
    render('t_bridge' + axis, 0)

for i in range(4): lot(i); road(i); walk(i); water(i)
for k in ('lanex', 'laney', 'crossx', 'crossy'): road(0, k)
for q in 'nsew':
    for i in range(2): water(i, q)
bridge('x'); bridge('y')
def data(dens, v):
    r = random.Random(500 + dens * 10 + v)
    B.clear_models(); m = B.Model(); m.root.rotation_euler = (0, 0, math.radians(-45))
    B.camera_iso(48, 36, ss=4)
    for _ in range(2 + dens * 2):
        x, y = r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35); hgt = r.uniform(0.04, 0.12 + dens * 0.05)
        m.box(P(x, y, hgt / 2), (0.09, 0.09, hgt), M['dark'], 0)
        m.box(P(x, y, hgt + 0.004), (0.07, 0.07, 0.008), refl_c if r.random() < 0.7 else M['blue'], 0)
        m.box(P(x, y, 0.002), (0.16, 0.16, 0.003), refl_c, 0)
    render('t_data', dens * 3 + v)
    B.camera_iso(48, 24, ss=4)
for dens in range(4):
    for v in range(3): data(dens, v)
print('TILES DONE')
