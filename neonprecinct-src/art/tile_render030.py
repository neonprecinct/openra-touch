# blender -b -P tile_render030.py : Neon Precinct 0.3.0 CITY terrain tiles (1 cell each, iso camera).
# Lit wet asphalt, white edge lines + double-yellow centre, zebra crosswalks, curbed sidewalks, quay walls, bridges.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import blib as B
import btex
OUT = os.path.join(os.path.dirname(__file__), 'tmp', 'tiles'); os.makedirs(OUT, exist_ok=True)
B.reset()
bpy.data.objects['ground'].hide_render = True
sc = bpy.context.scene; sc.cycles.samples = 40
bpy.data.lights['sun'].energy = 2.6
bpy.data.lights['fill'].energy = 0.9
B.camera_iso(48, 24, ss=4)
for n in bpy.context.scene.world.node_tree.nodes:
    if n.type == 'BACKGROUND' and n.name != 'Background': n.inputs['Strength'].default_value = 0.22
M = B.std_mats()
ASPH = (0.026, 0.028, 0.034)
asphalt = B.mat('asphalt', ASPH, 0.0, 0.7)
conc = B.mat('conc2', (0.085, 0.087, 0.095), 0.0, 0.85)
curbm = B.mat('curbm', (0.19, 0.19, 0.2), 0.0, 0.8)
paver = B.mat('paver', (0.105, 0.107, 0.118), 0.0, 0.75)
crack = B.mat('crack', (0.012, 0.012, 0.014), 0.0, 1.0)
waterm = B.mat('waterm', (0.006, 0.02, 0.045), 0.2, 0.04)
wallm = B.mat('wallm', (0.11, 0.105, 0.10), 0.0, 0.9)
white = B.mat('white', (0.82, 0.82, 0.8), 0, 0.55)
yellow = B.mat('yellow', (0.95, 0.62, 0.06), 0, 0.5, emit=(1, 0.55, 0.05), estr=0.25)
zebra = B.mat('zebra', (0.8, 0.8, 0.78), 0, 0.55)
refl_m = B.mat('reflm', (0.6, 0.05, 0.6), 0, 0.1, emit=(0.9, 0.08, 0.9), estr=0.6)
refl_c = B.mat('reflc', (0.05, 0.4, 0.7), 0, 0.1, emit=(0.08, 0.6, 1.0), estr=0.6)
refl_w = B.mat('reflw', (0.7, 0.5, 0.2), 0, 0.1, emit=(1.0, 0.65, 0.3), estr=0.8)
oil = B.mat('oil', (0.01, 0.01, 0.012), 0.3, 0.15)
grate = B.mat('grate', (0.03, 0.03, 0.035), 0.8, 0.4)
btex.asphalt(asphalt, ASPH)
btex.weathered_concrete(conc, (0.085, 0.087, 0.095), 0.85)
btex.weathered_concrete(curbm, (0.19, 0.19, 0.2), 0.8)
btex.weathered_concrete(wallm, (0.11, 0.105, 0.10), 0.9)
btex.paver(paver, (0.105, 0.107, 0.118))
btex.water(waterm, (0.006, 0.02, 0.045))
btex.worn_paint(white, (0.82, 0.82, 0.8), ASPH)
btex.worn_paint(yellow, (0.95, 0.62, 0.06), ASPH)
btex.worn_paint(zebra, (0.8, 0.8, 0.78), ASPH)
SIDES = {'n': (0, -1), 's': (0, 1), 'w': (-1, 0), 'e': (1, 0)}

def cell():
    B.clear_models()
    m = B.Model(); m.root.rotation_euler = (0, 0, math.radians(-45)); return m
def P(cx, cy, z=0.0): return (cx, -cy, z)
def plane(m, mat, z=0.0, s=1.08): m.box((0, 0, z - 0.02), (s, s, 0.04), mat, 0)
def bx(m, c, s, mat): m.box(P(*c), (s[0], s[1], s[2]), mat, 0)
def render(name, i): B.render_to(os.path.join(OUT, '%s_%d.png' % (name, i)))
def scatter(m, r, mat, n, size=0.03, z=0.002):
    for _ in range(n):
        bx(m, (r.uniform(-0.45, 0.45), r.uniform(-0.45, 0.45), z), (r.uniform(size * 0.5, size * 2), r.uniform(size * 0.3, size), 0.003), mat)
def glints(m, r, n, z=0.0012):
    # neon reflections streaking in the wet road
    for _ in range(n):
        mt = r.choice((refl_m, refl_c, refl_w, refl_c))
        bx(m, (r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35), z), (r.uniform(0.02, 0.05), r.uniform(0.12, 0.3), 0.002), mt)
def side_line(m, d, mat, off=0.36, w=0.045, dash=False):
    dx, dy = SIDES[d]
    if dash:
        for k in (-0.3, 0.2):
            c = (dx * off + (k if dy else 0), dy * off + (k if dx else 0), 0.0016)
            bx(m, c, (0.3, w, 0.003) if dy else (w, 0.3, 0.003), mat)
    else:
        bx(m, (dx * off, dy * off, 0.0016), (1.08, w, 0.003) if dy else (w, 1.08, 0.003), mat)

def base_road(i, seed):
    r = random.Random(seed + i); m = cell(); plane(m, asphalt)
    scatter(m, r, crack, 4, 0.04)
    if r.random() < 0.15: bx(m, (r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), 0.001), (0.25, 0.18, 0.003), oil)
    glints(m, r, 1)
    return r, m
def road(i):
    r, m = base_road(i, 200)
    if i == 2: m.cyl(P(0.1, 0.1, 0.002), 0.12, 0.004, grate, verts=16)
    render('t_road', i)
def lane(axis, i):  # centre row of a 3-wide road: double yellow
    r, m = base_road(i, 230 + (0 if axis == 'x' else 7))
    for o in (-0.05, 0.05):
        if axis == 'x': bx(m, (0, o, 0.0016), (1.08, 0.035, 0.003), yellow)
        else: bx(m, (o, 0, 0.0016), (0.035, 1.08, 0.003), yellow)
    render('t_lane' + axis, i)
def edge(d, i):  # road cell next to the curb: solid white edge line + gutter grate
    r, m = base_road(i, 260 + 'nsew'.index(d) * 5)
    side_line(m, d, white, 0.33, 0.045)
    dx, dy = SIDES[d]
    bx(m, (dx * 0.46, dy * 0.46, 0.0012), (1.0, 0.08, 0.003) if dy else (0.08, 1.0, 0.003), B.mat('gutter', (0.02, 0.022, 0.026), 0.2, 0.15))
    if i == 1: bx(m, (dx * 0.42 + (0.2 if dy else 0), dy * 0.42 + (0.2 if dx else 0), 0.002), (0.16, 0.08, 0.004) if dy else (0.08, 0.16, 0.004), grate)
    render('t_edge' + d, i)
def crossw(axis, i):
    r, m = base_road(i, 300 + (0 if axis == 'x' else 3))
    for k in range(5):
        if axis == 'x': bx(m, (0, -0.4 + k * 0.2, 0.0018), (0.86, 0.1, 0.003), zebra)
        else: bx(m, (-0.4 + k * 0.2, 0, 0.0018), (0.1, 0.86, 0.003), zebra)
    render('t_cross' + axis, i)
def walk_base(r, m):
    plane(m, paver, 0.05)
    for k in range(-2, 3):
        bx(m, (k * 0.2 + 0.1, 0, 0.051), (0.01, 1.0, 0.003), conc); bx(m, (0, k * 0.2 + 0.1, 0.051), (1.0, 0.01, 0.003), conc)
    for _ in range(2):
        bx(m, (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 0.0515), (r.uniform(0.08, 0.2), r.uniform(0.06, 0.15), 0.002), B.mat('grime', (0.06, 0.06, 0.065), 0, 0.3))
def walk(i):
    r = random.Random(400 + i); m = cell(); walk_base(r, m)
    if i == 2: bx(m, (0.25, -0.25, 0.09), (0.1, 0.1, 0.08), B.mat('bin', (0.05, 0.07, 0.09), 0.6, 0.4))
    if i == 3: bx(m, (-0.2, 0.2, 0.075), (0.16, 0.16, 0.05), B.mat('planter', (0.15, 0.14, 0.13), 0, 0.9)); m.sphere(P(-0.2, 0.2, 0.15), 0.08, B.mat('shrub', (0.02, 0.06, 0.035), 0, 0.8), seg=8)
    render('t_walk', i)
def curb(d, i):
    r = random.Random(450 + i + 'nsew'.index(d) * 7); m = cell(); walk_base(r, m)
    dx, dy = SIDES[d]
    bx(m, (dx * 0.44, dy * 0.44, 0.03), (1.0, 0.12, 0.06) if dy else (0.12, 1.0, 0.06), curbm)
    if i == 1:  # bollard
        m.cyl(P(dx * 0.32 + (0.25 if dy else 0), dy * 0.32 + (0.25 if dx else 0), 0.1), 0.025, 0.1, M['steel'], verts=8)
    render('t_curb' + d, i)
def lot(i):
    r = random.Random(100 + i); m = cell(); plane(m, conc)
    for _ in range(3): bx(m, (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), 0.001), (r.uniform(0.2, 0.5), 0.012, 0.003), crack)
    if i % 2 == 0: bx(m, (r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2), 0.001), (0.3, 0.2, 0.003), oil)
    if i == 1:
        for k in (-0.3, 0.0, 0.3): bx(m, (k, 0, 0.0016), (0.025, 0.6, 0.003), white)
    glints(m, r, 1)
    render('t_lot', i)
def water(i, quay=None):
    r = random.Random(500 + i); m = cell(); plane(m, waterm, -0.12)
    for _ in range(4):
        mt = r.choice((refl_m, refl_c, refl_w))
        bx(m, (r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), -0.118), (r.uniform(0.03, 0.06), r.uniform(0.1, 0.3), 0.002), mt)
    if quay:
        dx, dy = SIDES[quay]
        bx(m, (dx * 0.42, dy * 0.42, -0.04), (1.0, 0.16, 0.16) if dy else (0.16, 1.0, 0.16), wallm)   # embankment wall
        bx(m, (dx * 0.42, dy * 0.42, 0.045), (1.02, 0.2, 0.03) if dy else (0.2, 1.02, 0.03), curbm)     # coping
        bx(m, (dx * 0.34, dy * 0.34, -0.1), (1.0, 0.01, 0.03) if dy else (0.01, 1.0, 0.03), B.mat('slime', (0.02, 0.04, 0.03), 0, 0.3))
        if i == 1: bx(m, (dx * 0.42, dy * 0.42, 0.09), (0.6, 0.02, 0.05) if dy else (0.02, 0.6, 0.05), M['steel'])
    render('t_water' if not quay else 't_quay' + quay, i)
def bridge(axis):
    m = cell(); plane(m, waterm, -0.12)
    bx(m, (0, 0, 0.0), (1.02, 0.86, 0.08) if axis == 'x' else (0.86, 1.02, 0.08), conc)
    bx(m, (0, 0, -0.08), (1.02, 0.5, 0.08) if axis == 'x' else (0.5, 1.02, 0.08), wallm)
    for s in (-1, 1):
        if axis == 'x':
            bx(m, (0, s * 0.44, 0.09), (1.02, 0.04, 0.1), M['steel']); bx(m, (0, s * 0.44, 0.145), (1.02, 0.014, 0.014), M['cyan'])
        else:
            bx(m, (s * 0.44, 0, 0.09), (0.04, 1.02, 0.1), M['steel']); bx(m, (s * 0.44, 0, 0.145), (0.014, 1.02, 0.014), M['cyan'])
    for o in (-0.05, 0.05):
        if axis == 'x': bx(m, (0, o, 0.0416), (1.0, 0.03, 0.003), yellow)
        else: bx(m, (o, 0, 0.0416), (0.03, 1.0, 0.003), yellow)
    render('t_bridge' + axis, 0)

for i in range(4): lot(i); road(i); walk(i); water(i)
for a in 'xy':
    for i in range(2): lane(a, i)
    crossw(a, 0)
for d in 'nsew':
    for i in range(2): edge(d, i); curb(d, i); water(i, d)
bridge('x'); bridge('y')
def data(dens, v):
    r = random.Random(500 + dens * 10 + v)
    B.clear_models(); m = B.Model(); m.root.rotation_euler = (0, 0, math.radians(-45))
    B.camera_iso(48, 36, ss=4)
    plane(m, conc)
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
