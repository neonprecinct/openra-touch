# Neon Precinct 0.3.0 look-dev mockup: one in-game-scale iso scene (48x24 cell) rendered in Cycles.
# blender -b -P preview030.py -- out.png WIDTH SAMPLES
import bpy, math, random, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/p030.png'
W = int(argv[1]) if len(argv) > 1 else 1150
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
H = int(W * 0.8)
ZOOM = W / 1150.0
random.seed(30)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.glossy_bounces = 3
sc.cycles.diffuse_bounces = 2; sc.cycles.transparent_max_bounces = 6
sc.render.threads_mode = 'FIXED'; sc.render.threads = 8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.6
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.010, 0.013, 0.025, 1); bg.inputs[1].default_value = 1.0

ROOT = bpy.data.objects.new('root', None); sc.collection.objects.link(ROOT); ROOT.rotation_euler = (0, 0, math.radians(45))
def link(o):
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    o.parent = ROOT; return o

# ---------- materials ----------
M = {}
def P(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def noise(nt, lk, scale, detail=6, coord='Object'):
    tc = nt.new('ShaderNodeTexCoord'); n = nt.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    lk.new(tc.outputs[coord], n.inputs['Vector']); return n
def ramp(nt, lk, src, a, b, p0=0.35, p1=0.65):
    r = nt.new('ShaderNodeValToRGB'); lk.new(src, r.inputs[0])
    r.color_ramp.elements[0].position = p0; r.color_ramp.elements[1].position = p1
    r.color_ramp.elements[0].color = a; r.color_ramp.elements[1].color = b; return r
def bump(nt, lk, bsdf, src, s=0.3):
    b = nt.new('ShaderNodeBump'); b.inputs['Strength'].default_value = s
    lk.new(src, b.inputs['Height']); lk.new(b.outputs['Normal'], bsdf.inputs['Normal'])

def concrete(name, c, rough=0.85):
    if name in M: return M[name]
    m, nt, lk, b = P(name)
    n = noise(nt, lk, 3.0); r = ramp(nt, lk, n.outputs['Fac'], (c[0]*0.55, c[1]*0.55, c[2]*0.55, 1), (c[0]*1.15, c[1]*1.15, c[2]*1.15, 1))
    lk.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    bump(nt, lk, b, noise(nt, lk, 25.0).outputs['Fac'], 0.15)
    M[name] = m; return m

def facade(name, c, lit=0.30, warm=(1.0, 0.62, 0.30), cool=(0.35, 0.75, 1.0), bw=0.36, rh=0.42):
    """Concrete/steel facade with a window grid; random lit panes (warm or cool)."""
    if name in M: return M[name]
    m, nt, lk, b = P(name)
    tc = nt.new('ShaderNodeTexCoord'); sep = nt.new('ShaderNodeSeparateXYZ'); lk.new(tc.outputs['Object'], sep.inputs[0])
    add = nt.new('ShaderNodeMath'); add.operation = 'ADD'; lk.new(sep.outputs[0], add.inputs[0]); lk.new(sep.outputs[1], add.inputs[1])
    comb = nt.new('ShaderNodeCombineXYZ'); lk.new(add.outputs[0], comb.inputs[0]); lk.new(sep.outputs[2], comb.inputs[1])
    def brick(c1, c2, mort):
        k = nt.new('ShaderNodeTexBrick'); k.offset = 0.0; k.squash = 1.0
        k.inputs['Color1'].default_value = c1; k.inputs['Color2'].default_value = c2; k.inputs['Mortar'].default_value = mort
        k.inputs['Scale'].default_value = 1.0; k.inputs['Mortar Size'].default_value = 0.13
        k.inputs['Brick Width'].default_value = bw; k.inputs['Row Height'].default_value = rh; k.inputs['Bias'].default_value = 0
        lk.new(comb.outputs[0], k.inputs['Vector']); return k
    mask = brick((1,1,1,1), (1,1,1,1), (0,0,0,1))
    rnd = brick((1,1,1,1), (0,0,0,1), (0,0,0,1))
    rnd2 = brick((1,1,1,1), (0,0,0,1), (0,0,0,1)); rnd2.inputs['Scale'].default_value = 1.0001
    gt = nt.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1 - lit
    bwm = nt.new('ShaderNodeRGBToBW'); lk.new(rnd.outputs['Color'], bwm.inputs[0]); lk.new(bwm.outputs[0], gt.inputs[0])
    mk = nt.new('ShaderNodeRGBToBW'); lk.new(mask.outputs['Color'], mk.inputs[0])
    on = nt.new('ShaderNodeMath'); on.operation = 'MULTIPLY'; lk.new(gt.outputs[0], on.inputs[0]); lk.new(mk.outputs[0], on.inputs[1])
    # per-pane hue: warm vs cool
    bw2 = nt.new('ShaderNodeRGBToBW'); lk.new(rnd2.outputs['Color'], bw2.inputs[0])
    hue = nt.new('ShaderNodeMix'); hue.data_type = 'RGBA'; lk.new(bw2.outputs[0], hue.inputs['Factor'])
    hue.inputs['A'].default_value = (*warm, 1); hue.inputs['B'].default_value = (*cool, 1)
    es = nt.new('ShaderNodeMath'); es.operation = 'MULTIPLY'; es.inputs[1].default_value = 2.2; lk.new(on.outputs[0], es.inputs[0])
    lk.new(hue.outputs['Result'], b.inputs['Emission Color']); lk.new(es.outputs[0], b.inputs['Emission Strength'])
    # facade colour: grimy concrete, glass dark
    n = noise(nt, lk, 2.2); gr = ramp(nt, lk, n.outputs['Fac'], (c[0]*0.5, c[1]*0.5, c[2]*0.5, 1), (c[0]*1.2, c[1]*1.2, c[2]*1.2, 1))
    col = nt.new('ShaderNodeMix'); col.data_type = 'RGBA'; lk.new(mk.outputs[0], col.inputs['Factor'])
    lk.new(gr.outputs[0], col.inputs['A']); col.inputs['B'].default_value = (0.01, 0.012, 0.02, 1)
    lk.new(col.outputs['Result'], b.inputs['Base Color'])
    ro = nt.new('ShaderNodeMix'); ro.data_type = 'FLOAT'; lk.new(mk.outputs[0], ro.inputs['Factor'])
    ro.inputs['A'].default_value = 0.8; ro.inputs['B'].default_value = 0.12; lk.new(ro.outputs['Result'], b.inputs['Roughness'])
    M[name] = m; return m

def paint(name, c, metal=0.6, rough=0.35):
    if name in M: return M[name]
    m, nt, lk, b = P(name)
    n = noise(nt, lk, 9.0); r = ramp(nt, lk, n.outputs['Fac'], (c[0]*0.6, c[1]*0.6, c[2]*0.6, 1), (*c, 1), 0.3, 0.6)
    lk.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = 0.4
    M[name] = m; return m

def emit(name, c, s=6.0):
    if name in M: return M[name]
    m, nt, lk, b = P(name)
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = s
    M[name] = m; return m

def glow_volume(name, c, s=0.6, alpha=0.25):
    if name in M: return M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree.nodes; lk = m.node_tree.links
    for n in list(nt): nt.remove(n)
    out = nt.new('ShaderNodeOutputMaterial'); e = nt.new('ShaderNodeEmission'); t = nt.new('ShaderNodeBsdfTransparent'); mx = nt.new('ShaderNodeAddShader')
    e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = s
    lk.new(e.outputs[0], mx.inputs[0]); lk.new(t.outputs[0], mx.inputs[1]); lk.new(mx.outputs[0], out.inputs[0])
    M[name] = m; return m

def asphalt():
    if 'asph' in M: return M['asph']
    m, nt, lk, b = P('asph')
    n = noise(nt, lk, 1.2, 4); pud = ramp(nt, lk, n.outputs['Fac'], (0.6, 0.6, 0.6, 1), (0.04, 0.04, 0.04, 1), 0.52, 0.6)
    lk.new(pud.outputs[0], b.inputs['Roughness'])
    g = noise(nt, lk, 14.0); col = ramp(nt, lk, g.outputs['Fac'], (0.025, 0.027, 0.032, 1), (0.075, 0.075, 0.082, 1))
    lk.new(col.outputs[0], b.inputs['Base Color'])
    vo = nt.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 0.7
    tc = nt.new('ShaderNodeTexCoord'); lk.new(tc.outputs['Object'], vo.inputs['Vector'])
    cr = ramp(nt, lk, vo.outputs['Distance'], (0, 0, 0, 1), (1, 1, 1, 1), 0.0, 0.03)
    bump(nt, lk, b, cr.outputs[0], 0.08)
    M['asph'] = m; return m

def water():
    if 'water' in M: return M['water']
    m, nt, lk, b = P('water')
    b.inputs['Base Color'].default_value = (0.004, 0.01, 0.018, 1); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Specular IOR Level'].default_value = 0.8
    w = nt.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3; w.inputs['Distortion'].default_value = 6
    tc = nt.new('ShaderNodeTexCoord'); lk.new(tc.outputs['Object'], w.inputs['Vector'])
    bump(nt, lk, b, w.outputs['Fac'], 0.08)
    M['water'] = m; return m

PAINTLINE = None
# ---------- geometry ----------
def box(u, v, w, d, h, z0, mat, bevel=0.0, name='b'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name
    o.scale = (w, d, h); bpy.ops.object.transform_apply(scale=True)
    o.location = (u, v, z0 + h / 2)
    o.data.materials.append(mat)
    if bevel:
        bm = o.modifiers.new('bev', 'BEVEL'); bm.width = bevel; bm.segments = 2
    return link(o)
def cyl(u, v, r, h, z0, mat, verts=16, rot=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(u, v, z0 + h / 2))
    o = bpy.context.active_object; o.data.materials.append(mat)
    if rot: o.rotation_euler = rot
    return link(o)
def sph(u, v, z, r, mat, sx=1, sy=1, sz=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=(u, v, z))
    o = bpy.context.active_object; o.scale = (sx, sy, sz); o.data.materials.append(mat); bpy.ops.object.shade_smooth()
    return link(o)
def light(kind, u, v, z, color, energy, size=0.2, rot=None, spot=None):
    L = bpy.data.lights.new('l', kind); L.color = color; L.energy = energy
    if kind in ('POINT', 'SPOT'): L.shadow_soft_size = size
    if kind == 'AREA': L.size = size
    if spot: L.spot_size = spot; L.spot_blend = 0.4
    o = bpy.data.objects.new('l', L); o.location = (u, v, z)
    if rot: o.rotation_euler = rot
    return link(o)
def text(s, u, v, z, size, mat, face='-u', ext=0.02):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = ext
    o = bpy.data.objects.new('t', cu); o.data.materials.append(mat); o.location = (u, v, z)
    o.rotation_euler = (math.radians(90), 0, math.radians(-90) if face == '-u' else 0)
    return link(o)
def poly_plate(pts, u, v, z, mat, face='-u', th=0.05):
    """flat emblem from 2D outline pts (x right, y up) mounted on a facade."""
    me = bpy.data.meshes.new('p'); import bmesh
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, y)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); 
    for e in r['geom']:
        if isinstance(e, bmesh.types.BMVert): e.co.y += th
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('p', me); o.data.materials.append(mat); o.location = (u, v, z)
    o.rotation_euler = (0, 0, math.radians(-90) if face == '-u' else 0)
    return link(o)
SHIELD = [(-0.5, 0.55), (0.5, 0.55), (0.5, 0.05), (0.32, -0.32), (0, -0.6), (-0.32, -0.32), (-0.5, 0.05)]

# ---------- palette ----------
BLUE = (0.10, 0.35, 1.0); MAG = (1.0, 0.08, 0.75); CYAN = (0.2, 0.85, 1.0); WARM = (1.0, 0.55, 0.22)
POL = paint('pol', (0.05, 0.14, 0.45)); POLD = paint('pold', (0.03, 0.035, 0.05), 0.7, 0.4)
HKR = paint('hkr', (0.28, 0.03, 0.22)); HKD = paint('hkd', (0.03, 0.02, 0.03), 0.7, 0.4)
EB = emit('eb', BLUE, 8); EM = emit('em', MAG, 8); EC = emit('ec', CYAN, 6); EW = emit('ew', WARM, 6); EWH = emit('ewh', (1, 1, 1), 5)
ER = emit('er', (1, 0.05, 0.05), 10); TIRE = paint('tire', (0.01, 0.01, 0.01), 0.0, 0.8)
SIDE = concrete('side', (0.11, 0.115, 0.13), 0.55); CURB = concrete('curb', (0.2, 0.2, 0.22), 0.7)
LINE = paint('line', (0.8, 0.8, 0.75), 0.0, 0.6); YEL = paint('yel', (0.6, 0.42, 0.05), 0.0, 0.6)
ROOF = concrete('roof', (0.06, 0.065, 0.075)); STEEL = paint('steel', (0.08, 0.085, 0.095), 0.8, 0.45)
WALL = concrete('wall', (0.10, 0.10, 0.11))
TREE = paint('tree', (0.02, 0.05, 0.03), 0.0, 0.8); TRUNK = paint('trunk', (0.05, 0.03, 0.02), 0, 0.8)

# ---------- ground: asphalt everywhere, sidewalks on blocks, canal ----------
EXT = 34
box(0, 0, EXT * 2, EXT * 2, 0.02, -0.02, asphalt(), name='ground')
CAN_U = (-14.5, -10.5)   # canal across u
ROAD = 2.6; SW = 1.3
def block_ok(u0, u1, v0, v1):
    return True
def sidewalk_block(u0, u1, v0, v1):
    box((u0 + u1) / 2, (v0 + v1) / 2, u1 - u0, v1 - v0, 0.10, 0, SIDE, name='sw')
    # curb ring
    for (a, b, w, d) in (((u0 + u1) / 2, v0, u1 - u0, 0.12), ((u0 + u1) / 2, v1, u1 - u0, 0.12), (u0, (v0 + v1) / 2, 0.12, v1 - v0), (u1, (v0 + v1) / 2, 0.12, v1 - v0)):
        box(a, b, w, d, 0.12, 0, CURB, name='curb')
# block grid: roads at multiples of 10 along u and v (main crossing at 0)
LINES_U = [-30, -20, -10, 0, 10, 20, 30]  # road centre lines (u = const)
LINES_V = [-30, -20, -10, 0, 10, 20, 30]
BLOCKS = []
for i in range(len(LINES_U) - 1):
    for j in range(len(LINES_V) - 1):
        u0, u1 = LINES_U[i] + ROAD, LINES_U[i + 1] - ROAD
        v0, v1 = LINES_V[j] + ROAD, LINES_V[j + 1] - ROAD
        if u1 > CAN_U[0] - 0.5 and u0 < CAN_U[1] + 0.5 and not (LINES_U[i] == -20):
            pass
        BLOCKS.append((u0, u1, v0, v1))
# canal replaces the road at u=-10..? keep a canal strip between u -14.5..-10.5 (blocks trimmed)
def trim(b):
    u0, u1, v0, v1 = b
    if u0 < CAN_U[1] and u1 > CAN_U[0]:
        if (u0 + u1) / 2 < (CAN_U[0] + CAN_U[1]) / 2: u1 = CAN_U[0] - 0.6
        else: u0 = CAN_U[1] + 0.6
    return (u0, u1, v0, v1)
BLOCKS = [trim(b) for b in BLOCKS]
for b in BLOCKS: sidewalk_block(*b)
# canal: water sunk with embankment walls; bridge on the main road (v=0)
cw = CAN_U[1] - CAN_U[0]; cu = (CAN_U[0] + CAN_U[1]) / 2
box(cu, 0, cw, EXT * 2, 0.02, -0.01, water(), name='water')
for uu in CAN_U:
    box(uu, 0, 0.5, EXT * 2, 0.35, -0.2, WALL, name='emb')
for vv in (-20, -10, 10, 20):
    pass
# bridge deck at v=0 and v=-20
for vb in (0,):
    box(cu, vb, cw + 1.4, 4.6, 0.25, 0.05, concrete('deck', (0.09, 0.09, 0.1)), name='bridge')
    for s in (-1, 1):
        box(cu, vb + s * 2.25, cw + 1.4, 0.15, 0.4, 0.3, STEEL, name='rail')
    for k in range(-1, 2):
        box(cu + k * 1.3, vb + 2.3, 0.08, 0.08, 0.08, 0.7, EC if k % 2 else EB)
# lane markings on main roads (u=0 and v=0 lines) + crosswalks at the crossing
def dashes_along_u(v, u0, u1, mat, wd=0.08, dash=0.8, gap=0.6):
    u = u0
    while u < u1:
        if not (CAN_U[0] - 0.7 < u < CAN_U[1] + 0.7): box(u + dash / 2, v, dash, wd, 0.005, 0.0, mat, name='dash')
        u += dash + gap
def dashes_along_v(u, v0, v1, mat, wd=0.08, dash=0.8, gap=0.6):
    v = v0
    while v < v1:
        box(u, v + dash / 2, wd, dash, 0.005, 0.0, mat, name='dash'); v += dash + gap
for c in LINES_V:
    for s in (-0.07, 0.07): pass
    dashes_along_u(c, -EXT, EXT, LINE if c else YEL)
for c in LINES_U:
    if CAN_U[0] < c < CAN_U[1]: continue
    dashes_along_v(c, -EXT, EXT, LINE if c else YEL)
def crosswalk(cu_, cv_, along_u):
    for k in range(-5, 6):
        if along_u: box(cu_ + k * 0.35, cv_, 0.18, 0.9, 0.005, 0.0, LINE, name='zebra')
        else: box(cu_, cv_ + k * 0.35, 0.9, 0.18, 0.005, 0.0, LINE, name='zebra')
for (a, b) in ((0, 0), (10, 0), (0, -10), (0, 10), (10, 10), (10, -10)):
    crosswalk(a, b - 2.6, True); crosswalk(a, b + 2.6, True); crosswalk(a - 2.6, b, False); crosswalk(a + 2.6, b, False)

# ---------- buildings ----------
def rooftop(u, v, w, d, top):
    box(u, v, w, d, 0.2, top, ROOF, name='roof')
    for s in (-1, 1):
        box(u + s * w / 2, v, 0.1, d, 0.35, top, WALL); box(u, v + s * d / 2, w, 0.1, 0.35, top, WALL)
    for k in range(random.randint(2, 4)):
        box(u + random.uniform(-w / 3, w / 3), v + random.uniform(-d / 3, d / 3), random.uniform(0.4, 0.8), random.uniform(0.4, 0.8), random.uniform(0.25, 0.5), top + 0.2, STEEL, 0.03, 'ac')
    if random.random() < 0.5:
        cyl(u + w / 4, v + d / 4, 0.3, 0.7, top + 0.2, STEEL)
    if random.random() < 0.6:
        a = cyl(u - w / 3, v + d / 3, 0.03, random.uniform(1.0, 2.2), top + 0.2, STEEL, 6)
        box(u - w / 3, v + d / 3, 0.07, 0.07, 0.07, top + 0.2 + 2.2, ER)
def tower(u, v, w, d, h, c, lit=0.4, trim=None, name='t'):
    f = facade('fac_%s' % name, c, lit)
    box(u, v, w, d, h, 0.1, f, name=name)
    # floor ledges every ~1.6
    z = 1.6
    while z < h - 0.3:
        box(u, v, w + 0.08, d + 0.08, 0.06, z, WALL, name='ledge'); z += 1.6 + random.choice((0, 0.8))
    if trim:
        for (su, sv) in ((-1, -1), (1, -1), (-1, 1)):
            box(u + su * w / 2, v + sv * d / 2, 0.07, 0.07, h, 0.1, trim, name='trim')
    rooftop(u, v, w, d, h + 0.1)
def setback(u, v, w, d, h, c, lit, trim, name):
    tower(u, v, w, d, h * 0.55, c, lit, None, name + 'a')
    tower(u + w * 0.08, v + d * 0.08, w * 0.7, d * 0.7, h, c, lit * 0.9, trim, name + 'b')

GREY = (0.12, 0.12, 0.13); BLUEGREY = (0.08, 0.10, 0.14); BROWN = (0.13, 0.11, 0.10); PURP = (0.12, 0.08, 0.13)
RESERVED = []
def reserve(u0, u1, v0, v1): RESERVED.append((u0, u1, v0, v1))

# --- Police HQ (left quadrant: u<0, v>0) ---
reserve(-10, -2, 2, 10)
ph = facade('fac_ph', BLUEGREY, 0.55, warm=(0.5, 0.75, 1.0), cool=(0.2, 0.5, 1.0))
box(-6.3, 6.3, 3.4, 3.4, 9.5, 0.1, ph, name='phq')
z = 1.6
while z < 9.2: box(-6.3, 6.3, 3.5, 3.5, 0.06, z, WALL); z += 1.6
for (su, sv) in ((-1, -1), (1, -1), (-1, 1)): box(-6.3 + su * 1.7, 6.3 + sv * 1.7, 0.09, 0.09, 9.5, 0.1, EB)
rooftop(-6.3, 6.3, 3.4, 3.4, 9.6)
# shield emblem + MPD on -u face and -v face
poly_plate([(x * 2.0, y * 2.0) for x, y in SHIELD], -6.3 - 1.75, 6.3, 6.4, emit('shield', (0.05, 0.25, 1.0), 5), '-u', 0.06)
text('MPD', -6.3 - 1.86, 6.3, 6.6, 0.75, EWH, '-u', 0.03)
poly_plate([(x * 1.2, y * 1.2) for x, y in SHIELD], -6.3, 6.3 - 1.75, 8.3, emit('shield', (0.05, 0.25, 1.0), 5), '-v', 0.05)
# annex with helipad
box(-4.0, 3.8, 3.4, 2.4, 2.0, 0.1, facade('fac_pa', BLUEGREY, 0.6, warm=(0.6, 0.8, 1.0)), name='annex')
box(-4.0, 3.8, 3.4, 2.4, 0.08, 2.1, ROOF)
cyl(-4.0, 3.8, 0.9, 0.03, 2.18, concrete('pad', (0.08, 0.09, 0.12)), 32)
for k in range(8):
    a = k * math.pi / 4; box(-4.0 + 0.95 * math.cos(a), 3.8 + 0.95 * math.sin(a), 0.08, 0.08, 0.04, 2.2, EB)
text('H', -4.0, 3.8, 2.24, 0.9, EWH, 'up', 0.0).rotation_euler = (0, 0, math.radians(-45))
# police garage
box(-8.8, 3.4, 2.2, 2.4, 1.6, 0.1, facade('fac_pg', BLUEGREY, 0.3), name='garage')
box(-8.8 + 1.12, 3.4, 0.05, 1.8, 0.9, 0.12, emit('gar', (0.15, 0.4, 1.0), 2.5))
rooftop(-8.8, 3.4, 2.2, 2.4, 1.7)

# --- billboard: "SAFETY THROUGH SURVEILLANCE" on the block below-left (u<0, v<0) ---
reserve(-8, -2, -8, -2)
bbu, bbv = -5.2, -3.2
for s in (-1, 1): cyl(bbu + s * 1.0, bbv + s * 1.0, 0.08, 2.0, 0.1, STEEL, 8)
bb = box(bbu, bbv, 0.12, 4.0, 2.2, 2.0, emit('bb', (0.02, 0.12, 0.6), 1.6), name='billboard')
bb.rotation_euler = (0, 0, math.radians(45))
t = text('SAFETY\nTHROUGH\nSURVEILLANCE', 0, 0, 0, 0.42, EWH, 'x', 0.01)
t.location = (bbu - 0.12, bbv - 0.12, 3.15); t.rotation_euler = (math.radians(90), 0, math.radians(-45))
sh = poly_plate([(x * 0.9, y * 0.9) for x, y in SHIELD], bbu + 0.9, bbv - 0.9, 3.1, emit('shield', (0.05, 0.25, 1.0), 5), 'x', 0.03)
sh.location = (bbu + 0.0, bbv + 0.0, 0); sh.rotation_euler = (0, 0, math.radians(-45))
sh.location = Vector((bbu, bbv, 3.1)) + Vector((-0.1, -0.1, 0)) + Vector((1.25, -1.25, 0)) * 0.0
light('AREA', bbu - 1.2, bbv - 1.2, 3.0, (0.2, 0.4, 1.0), 120, 3.0, (math.radians(90), 0, math.radians(-45)))
tower(-5.0, -6.2, 3.0, 2.4, 3.0, GREY, 0.35, None, 'bb_bldg')

# --- Hacker HQ (right quadrant: u>0, v<0) ---
reserve(2, 10, -10, -2)
hf = facade('fac_hq', PURP, 0.5, warm=(1.0, 0.3, 0.8), cool=(0.5, 0.2, 1.0))
box(6.4, -6.4, 3.4, 3.4, 8.0, 0.1, hf, name='hhq')
z = 1.6
while z < 7.8: box(6.4, -6.4, 3.5, 3.5, 0.06, z, WALL); z += 1.6
for (su, sv) in ((-1, -1), (1, -1), (-1, 1)): box(6.4 + su * 1.7, -6.4 + sv * 1.7, 0.09, 0.09, 8.0, 0.1, EM)
rooftop(6.4, -6.4, 3.4, 3.4, 8.1)
# dish
d = sph(6.0, -6.0, 8.9, 0.7, STEEL, 1, 1, 0.35); d.rotation_euler = (math.radians(40), 0, 0)
# skull emblem on -u face
SK = emit('skull', MAG, 6); DK = emit('skdark', (0.02, 0, 0.02), 0)
fu = 6.4 - 1.75
pts = [(math.cos(a) * 1.1, math.sin(a) * 1.0 + 0.2) for a in [i * 2 * math.pi / 20 for i in range(20)]]
poly_plate(pts, fu, -6.4, 5.2, SK, '-u', 0.05)
poly_plate([(-0.55, -0.6), (0.55, -0.6), (0.55, -1.15), (-0.55, -1.15)], fu, -6.4, 5.2, SK, '-u', 0.05)
for ex in (-0.42, 0.42):
    poly_plate([(ex + math.cos(a) * 0.3, 0.1 + math.sin(a) * 0.3) for a in [i * 2 * math.pi / 12 for i in range(12)]], fu - 0.06, -6.4, 5.2, DK, '-u', 0.03)
poly_plate([(-0.1, -0.35), (0.1, -0.35), (0, -0.1)], fu - 0.06, -6.4, 5.2, DK, '-u', 0.03)
light('AREA', fu - 1.5, -6.4, 5.2, MAG, 80, 2.0, (math.radians(90), 0, math.radians(-90)))
# hacker lab (low, magenta roof sigil) + graffiti strip
box(7.0, -3.2, 4.0, 1.8, 1.4, 0.1, facade('fac_hl', PURP, 0.5, warm=(1.0, 0.2, 0.7)), name='lab')
box(7.0, -3.2, 4.0, 1.8, 0.08, 1.5, ROOF)
cyl(7.0, -3.2, 0.6, 0.02, 1.58, EM, 6)
cyl(7.0, -3.2, 0.45, 0.03, 1.58, HKD, 6)
box(3.6, -8.4, 1.6, 2.6, 2.4, 0.1, facade('fac_h2', PURP, 0.35), name='hk2'); rooftop(3.6, -8.4, 1.6, 2.6, 2.5)

# --- ruined, burning block (top quadrant: u>0, v>0) ---
reserve(2, 8, 2, 8)
RUB = concrete('rub', (0.09, 0.085, 0.08))
for k in range(26):
    box(random.uniform(2.6, 7.6), random.uniform(2.6, 7.6), random.uniform(0.2, 0.8), random.uniform(0.2, 0.8), random.uniform(0.1, 0.4), 0.1, RUB).rotation_euler = (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), random.uniform(0, 3))
for (a, b, w, d, h) in ((3.0, 5.0, 0.25, 4.0, 2.2), (5.0, 3.0, 4.0, 0.25, 1.4), (7.2, 5.5, 0.25, 3.0, 1.0)):
    box(a, b, w, d, h, 0.1, facade('fac_ru', BROWN, 0.0))
FIRE = emit('fire', (1.0, 0.35, 0.05), 25); FIRE2 = emit('fire2', (1.0, 0.75, 0.25), 35)
SMOKE = glow_volume('smoke', (0.02, 0.02, 0.025), 0.0)
for (a, b, z, r) in ((4.0, 4.4, 0.6, 0.5), (5.6, 5.0, 0.5, 0.45), (3.4, 6.4, 1.6, 0.35), (6.4, 3.4, 0.5, 0.3)):
    sph(a, b, z, r, FIRE, 1, 1, 1.3); sph(a, b, z + 0.1, r * 0.55, FIRE2)
    light('POINT', a, b, z + 0.5, (1.0, 0.45, 0.12), 900 * r, 0.4)
def smoke_mat():
    if 'smk' in M: return M['smk']
    m = bpy.data.materials.new('smk'); m.use_nodes = True; nt = m.node_tree.nodes; lk = m.node_tree.links
    for n in list(nt): nt.remove(n)
    out = nt.new('ShaderNodeOutputMaterial'); v = nt.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = (0.05, 0.05, 0.06, 1); v.inputs['Density'].default_value = 1.2
    n = nt.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.5
    r = nt.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.45; r.color_ramp.elements[1].position = 0.7
    lk.new(n.outputs['Fac'], r.inputs[0]); lk.new(r.outputs[0], v.inputs['Density'])
    lk.new(v.outputs[0], out.inputs['Volume']); M['smk'] = m; return m
for k in range(7):
    sph(4.4 + k * 0.25, 4.6 + k * 0.1, 1.6 + k * 0.6, 0.6 + k * 0.12, smoke_mat())

# --- filler city ---
for (u0, u1, v0, v1) in BLOCKS:
    u = u0 + 0.3
    while u < u1 - 0.8:
        wv = random.uniform(2.0, 3.6); wv = min(wv, u1 - 0.3 - u)
        v = v0 + 0.3
        while v < v1 - 0.8:
            dv = random.uniform(2.0, 3.6); dv = min(dv, v1 - 0.3 - v)
            cu_, cv_ = u + wv / 2, v + dv / 2
            free = not any(a - 0.5 <= cu_ <= b + 0.5 and c - 0.5 <= cv_ <= e + 0.5 for a, b, c, e in RESERVED) and wv > 1 and dv > 1
            if free and random.random() < 0.22:
                free = False
                for q in range(3): cyl(cu_ + random.uniform(-0.6, 0.6), cv_ + random.uniform(-0.6, 0.6), 0.05, 0.4, 0.1, TRUNK, 6); 
                box(cu_, cv_, wv - 0.6, dv - 0.6, 0.02, 0.1, concrete('plaza', (0.09, 0.09, 0.1), 0.4))
            if free:
                far = (cu_ + cv_)  # far = top of screen; taller there
                h = random.uniform(1.0, 2.8) + max(0, far) * random.uniform(0.0, 0.18)
                c = random.choice((GREY, BLUEGREY, BLUEGREY, BROWN))
                trim = random.choice((None, None, None, None, None, EB, EM, EC))
                nm = 'f%d' % random.randint(0, 5)
                if h > 6 and random.random() < 0.5: setback(cu_, cv_, wv - 0.4, dv - 0.4, h, c, 0.35, trim, nm)
                else: tower(cu_, cv_, wv - 0.4, dv - 0.4, h, c, random.uniform(0.12, 0.32), trim, nm)
            v += dv
        u += wv

# ---------- street furniture ----------
LAMP = emit('lamp', (1.0, 0.8, 0.55), 20)
def lamp(u, v):
    cyl(u, v, 0.04, 1.4, 0.1, STEEL, 6); box(u, v, 0.25, 0.08, 0.05, 1.5, STEEL); box(u, v, 0.14, 0.06, 0.03, 1.47, LAMP)
    light('POINT', u, v, 1.4, (1.0, 0.75, 0.45), 18, 0.15)
for k in range(-26, 27, 5):
    for s in (-2.6, 2.6):
        if not (CAN_U[0] - 1 < k < CAN_U[1] + 1): lamp(k + 0.5, s)
        lamp(s, k + 0.5)
for k in range(-24, 25, 3):
    for uu in (CAN_U[0] - 0.9, CAN_U[1] + 0.9):
        if abs(k) > 3: cyl(uu, k, 0.05, 0.4, 0.1, TRUNK, 6); sph(uu, k, 0.75, 0.38, TREE)
CRATE = paint('crate', (0.16, 0.10, 0.05), 0.1, 0.7); CRATE2 = paint('crate2', (0.05, 0.08, 0.10), 0.5, 0.5)
for k in range(9):
    box(9.0 + random.uniform(-0.8, 0.8), -1.1 + random.uniform(-0.3, 0.3) - 2.0, 0.4, 0.4, 0.4, 0.1 + 0.4 * (k % 2), random.choice((CRATE, CRATE2)), 0.02)
for k in range(6):
    box(-2.9 + random.uniform(-0.2, 0.2), -9 + k * 0.6, 0.5, 0.25, 0.3, 0.1, concrete('jersey', (0.25, 0.24, 0.22)))

# ---------- units (1.4x chunkier than 0.2.1) ----------
def wheels(u, v, L, Wd, n=2):
    for i in range(n):
        for s in (-1, 1):
            cyl(u - L / 2 + 0.2 + i * (L - 0.4) / max(1, n - 1), v + s * Wd / 2, 0.16, 0.12, -0.06 + 0.16, TIRE, 12, (math.radians(90), 0, 0)).location.z = 0.18
def unit_root(u, v, yaw):
    e = bpy.data.objects.new('u', None); e.location = (u, v, 0); e.rotation_euler = (0, 0, math.radians(yaw)); link(e); return e
def parent_all(objs, e):
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = e
def apc(u, v, yaw):
    e = unit_root(u, v, yaw); objs = []
    objs.append(box(0, 0, 1.5, 0.85, 0.45, 0.18, POL, 0.06)); objs.append(box(-0.15, 0, 0.9, 0.75, 0.3, 0.63, POLD, 0.05))
    objs.append(box(0.76, 0, 0.04, 0.6, 0.12, 0.42, EWH))  # headlights
    objs.append(box(-0.15, -0.22, 0.12, 0.2, 0.06, 0.93, EB)); objs.append(box(-0.15, 0.22, 0.12, 0.2, 0.06, 0.93, ER))
    objs.append(box(0, -0.43, 1.3, 0.02, 0.05, 0.45, EB)); objs.append(box(0, 0.43, 1.3, 0.02, 0.05, 0.45, EB))
    for i in range(3):
        for s in (-1, 1): objs.append(cyl(-0.5 + i * 0.5, s * 0.42, 0.17, 0.12, 0, TIRE, 12, (math.radians(90), 0, 0)))
    for o in objs[-6:]: o.location.z = 0.17
    parent_all(objs, e)
    L = light('SPOT', u, v, 0.45, (0.9, 0.95, 1.0), 60, 0.05, (0, math.radians(80), math.radians(yaw)), math.radians(50)); L.parent = ROOT
    L.location = (u + 0.8 * math.cos(math.radians(yaw)), v + 0.8 * math.sin(math.radians(yaw)), 0.45)
    L.rotation_euler = (0, math.radians(90 + 12), math.radians(yaw))
    return e
def tank(u, v, yaw, tyaw=0):
    e = unit_root(u, v, yaw); objs = []
    objs.append(box(0, 0, 1.6, 1.0, 0.4, 0.15, POL, 0.06))
    for s in (-1, 1): objs.append(box(0, s * 0.52, 1.7, 0.22, 0.3, 0.0, POLD, 0.05))
    objs.append(cyl(0.05, 0, 0.36, 0.28, 0.55, POL, 16)); objs.append(cyl(0.6, 0, 0.06, 0.9, 0.7, STEEL, 8, (0, math.radians(90), 0)))
    objs[-1].location = (0.55, 0, 0.7); objs.append(box(0, -0.5, 1.4, 0.03, 0.05, 0.42, EB)); objs.append(box(0, 0.5, 1.4, 0.03, 0.05, 0.42, EB))
    parent_all(objs, e); return e
def hovercar(u, v, yaw, z=0.35):
    e = unit_root(u, v, yaw); objs = []
    b = sph(0, 0, z, 0.5, POL, 1.5, 0.7, 0.35); objs.append(b)
    objs.append(sph(0.1, 0, z + 0.15, 0.3, glow_volume('canopy', (0.3, 0.7, 1.0), 1.5), 1.2, 0.8, 0.5))
    objs.append(cyl(0, 0, 0.6, 0.02, z - 0.2, emit('under', (0.15, 0.5, 1.0), 12), 24)); objs[-1].scale = (1.3, 0.6, 1)
    parent_all(objs, e)
    l = light('POINT', u, v, 0.12, (0.2, 0.5, 1.0), 60, 0.5); return e
def heli(u, v, z, yaw, target):
    e = unit_root(u, v, yaw); e.location.z = z; objs = []
    objs.append(sph(0, 0, 0, 0.45, POL, 1.6, 0.8, 0.7)); objs.append(box(-1.0, 0, 1.2, 0.15, 0.15, -0.05, POLD))
    objs.append(box(-1.6, 0, 0.1, 0.04, 0.4, -0.1, POLD)); objs.append(sph(0.35, 0, 0.1, 0.25, glow_volume('canopy', (0.3, 0.7, 1.0), 1.5), 1.2, 0.9, 0.7))
    objs.append(cyl(0, 0, 1.5, 0.01, 0.4, glow_volume('rotor', (0.05, 0.05, 0.06), 0.0), 32)); objs.append(cyl(0, 0, 0.05, 0.12, 0.3, STEEL, 8))
    for s in (-1, 1): objs.append(box(0, s * 0.4, 1.0, 0.05, 0.05, -0.45, STEEL))
    objs.append(box(0.1, 0.25, 0.1, 0.1, 0.05, -0.32, ER)); objs.append(box(0.1, -0.25, 0.1, 0.1, 0.05, -0.32, EB))
    parent_all(objs, e)
    # searchlight cone + spot
    tu, tv = target
    src = Vector((u, v, z - 0.3)); dst = Vector((tu, tv, 0)); dvec = dst - src; L = dvec.length
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.02, radius2=0.9, depth=L, location=(0, 0, 0))
    c = bpy.context.active_object; c.data.materials.append(glow_volume('beam', (0.6, 0.8, 1.0), 0.35))
    c.location = (src + dst) / 2
    c.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler(); link(c)
    s = light('SPOT', 0, 0, 0, (0.75, 0.85, 1.0), 1800, 0.05, None, math.radians(30)); s.location = src
    s.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    return e
def spider(u, v, yaw, s=1.0):
    e = unit_root(u, v, yaw); objs = []
    objs.append(sph(0, 0, 0.55 * s, 0.38 * s, HKR, 1.3, 1.0, 0.6)); objs.append(sph(0.35 * s, 0, 0.6 * s, 0.2 * s, HKD))
    objs.append(box(0.5 * s, 0, 0.06, 0.25 * s, 0.05, 0.6 * s, EM))
    objs.append(box(-0.1, 0, 0.5 * s, 0.05, 0.03, 0.78 * s, EM))
    for k in range(6):
        a = math.radians(30 + k * 60) if k < 3 else math.radians(-30 - (k - 3) * 60)
        a = [0.6, 1.57, 2.5, -0.6, -1.57, -2.5][k]
        ca, sa = math.cos(a), math.sin(a)
        p1 = Vector((ca * 0.3 * s, sa * 0.3 * s, 0.55 * s)); p2 = Vector((ca * 0.75 * s, sa * 0.75 * s, 0.85 * s)); p3 = Vector((ca * 1.0 * s, sa * 1.0 * s, 0.0))
        for (pa, pb) in ((p1, p2), (p2, p3)):
            d = pb - pa
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.045 * s, depth=d.length, location=(pa + pb) / 2)
            c = bpy.context.active_object; c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); c.data.materials.append(HKD); link(c); objs.append(c)
        objs.append(sph(p2.x, p2.y, p2.z, 0.05 * s, EM))
    parent_all(objs, e)
    light('POINT', u, v, 0.3, MAG, 25, 0.3)
    return e
def drone(u, v, z):
    e = unit_root(u, v, 0); e.location.z = z; objs = [box(0, 0, 0.35, 0.35, 0.1, 0, HKD, 0.02)]
    for (a, b) in ((0.25, 0.25), (-0.25, 0.25), (0.25, -0.25), (-0.25, -0.25)):
        objs.append(cyl(a, b, 0.14, 0.01, 0.08, EM, 12))
    parent_all(objs, e); light('POINT', u, v, z - 0.1, MAG, 8, 0.2)
def trooper(u, v, team):
    body = POL if team == 'p' else HKR; vis = EB if team == 'p' else EM
    cyl(u, v, 0.09, 0.35, 0.05, POLD if team == 'p' else HKD, 8); cyl(u, v, 0.12, 0.25, 0.4, body, 8)
    sph(u, v, 0.74, 0.09, body); box(u - 0.07, v - 0.07, 0.05, 0.12, 0.03, 0.74, vis).rotation_euler = (0, 0, math.radians(45))
    if team == 'p': box(u - 0.12, v - 0.12, 0.03, 0.25, 0.35, 0.25, glow_volume('riot', (0.2, 0.5, 1.0), 0.6)).rotation_euler = (0, 0, math.radians(45))
def tracer(a, b, col):
    a = Vector(a); b = Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.025, depth=d.length * 0.4, location=a + d * 0.6)
    c = bpy.context.active_object; c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); c.data.materials.append(emit('tr' + str(col), col, 30)); link(c)
    sph(a.x + d.x * 0.08, a.y + d.y * 0.08, a.z, 0.09, emit('mz', (1.0, 0.8, 0.4), 40)); light('POINT', a.x, a.y, a.z + 0.1, (1.0, 0.7, 0.3), 40, 0.1)

# police column on the main road heading +u (toward the hackers)
apc(-6.0, -0.9, 0); apc(-3.4, -0.9, 0); tank(-1.0, 1.0, -20)
tank(0.9, -5.0, -90); apc(1.0, -8.0, -90)
hovercar(-12.5, 1.0, 0, 0.55)
heli(-2.0, 4.0, 4.5, -30, (1.5, -1.2))
for (a, b) in ((-3.6, 3.2), (-3.0, 3.0), (-3.3, 3.6), (-2.7, 3.5), (-3.9, 2.8), (-2.4, 2.9)): trooper(a, b, 'p')
# hacker forces
spider(4.4, -2.6, 160, 1.15); spider(6.2, 0.8, -160, 1.15); spider(3.0, -4.6, 135, 0.95)
drone(5.0, 1.8, 1.6); drone(2.6, -1.2, 1.9)
for (a, b) in ((3.2, -3.0), (3.6, -3.3), (2.9, -3.6), (4.2, -3.9), (3.5, -4.2), (2.7, 0.3), (3.3, 0.5), (8.2, -1.5)): trooper(a, b, 'h')
# fire exchange
tracer((-0.4, 1.0, 0.7), (3.6, -2.6, 0.5), (1.0, 0.75, 0.3)); tracer((-2.8, -0.9, 0.9), (2.8, -3.4, 0.5), (0.3, 0.7, 1.0))
tracer((4.2, -2.7, 0.6), (-0.6, 0.9, 0.6), (1.0, 0.2, 0.8)); tracer((6.0, 0.6, 0.6), (-0.8, 1.2, 0.6), (1.0, 0.2, 0.8))
# explosion on the road + burning wreck
for (a, b, r) in ((1.4, -0.6, 0.45), (2.0, 1.4, 0.3)):
    sph(a, b, 0.4, r, FIRE, 1, 1, 0.9); sph(a, b, 0.45, r * 0.5, FIRE2); light('POINT', a, b, 0.8, (1.0, 0.5, 0.15), 1100 * r, 0.3)
    for k in range(8): box(a + random.uniform(-0.8, 0.8), b + random.uniform(-0.8, 0.8), 0.12, 0.12, 0.06, 0.02, RUB).rotation_euler = (0, 0, random.uniform(0, 3))

# ---------- global light ----------
moon = bpy.data.lights.new('moon', 'SUN'); moon.energy = 0.55; moon.color = (0.55, 0.65, 1.0); moon.angle = math.radians(2)
mo = bpy.data.objects.new('moon', moon); sc.collection.objects.link(mo); mo.rotation_euler = (math.radians(45), 0, math.radians(135))
for (rot, col, en) in (((math.radians(70), 0, math.radians(200)), (0.2, 0.5, 1.0), 0.35), ((math.radians(70), 0, math.radians(160)), (1.0, 0.2, 0.8), 0.15)):
    l = bpy.data.lights.new('rim', 'SUN'); l.energy = en; l.color = col; o = bpy.data.objects.new('rim', l); sc.collection.objects.link(o); o.rotation_euler = rot

# ---------- camera: true 2:1 iso, 48 px per cell at W=1150 ----------
ISO_PX = 48 / math.sqrt(2) * ZOOM
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = W / ISO_PX; cam.clip_start = 0.1; cam.clip_end = 400
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
el = math.radians(30); dd = 120
co.location = (0.6, -dd * math.cos(el) + 1.2, dd * math.sin(el)); co.rotation_euler = (math.radians(90) - el, 0, 0)
bpy.ops.object.select_all(action='DESELECT')
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('PREVIEW_DONE', OUT)
