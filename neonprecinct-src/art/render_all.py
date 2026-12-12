# blender -b -P render_all.py -- <ids...>   renders raw frames to art/tmp/<sheet>/NNNN.png plus a json job file
import sys, os, math, json, importlib
sys.path.insert(0, os.path.dirname(__file__))
import bpy
import blib as B
import manifest as A
import models as MD
import detail030 as D
US = A.UNIT_SCALE
TMP = os.path.join(os.path.dirname(__file__), 'tmp')
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
FAC = lambda i: 'police' if i[0] == 'p' or i in ('riot', 'swat', 'intc', 'rmech') else 'hackers'
C45 = math.cos(math.radians(45))

def setup(w, h, anchor_px=None, ground=True, ortho=None):
    B.clear_models()
    sc = bpy.context.scene
    cam = B.camera_iso(w, h, anchor_px)
    if ortho: cam.data.ortho_scale = ortho
    bpy.data.objects['ground'].hide_render = not ground
    sc.view_layers[0].material_override = None
    return cam

def charred():
    return B.mat('charred', (0.03, 0.028, 0.026), 0.2, 0.9)

def dim_emission(objs):
    for o in objs:
        if o.type != 'MESH': continue
        for i, m in enumerate(o.data.materials):
            b = m.node_tree.nodes['Principled BSDF']
            if b.inputs['Emission Strength'].default_value > 0.5:
                key = m.name + '_dim'
                dm = bpy.data.materials.get(key) or m.copy()
                dm.name = key
                dm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.15
                o.data.materials[i] = dm

def out_dir(sheet):
    d = os.path.join(TMP, sheet); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(os.path.join(d, f))
    return d

JOBS = []
def job(sheet, w, h, n, kind='sprite', **kw):
    JOBS.append(dict(sheet=sheet, w=w, h=h, n=n, kind=kind, **kw))

def render_facings(sheet, w, h, build, n=32, ground=True, override=None, scale=1.0):
    d = out_dir(sheet)
    setup(w, h, ground=ground)
    M = B.std_mats(); m = B.Model(); build(m, M)
    m.root.scale = (scale, scale, scale)
    if override is not None: bpy.context.scene.view_layers[0].material_override = override
    for i in range(n):
        m.root.rotation_euler = (0, 0, math.radians(i * 360 / n))
        B.render_to(os.path.join(d, '%04d.png' % i))
    job(sheet, w, h, n)

def render_icon(sheet, build, span, yaw=150, zoff=0.0, ground=False, anchor=None, scale=1.0):
    d = out_dir(sheet)
    iw, ih = A.ICON
    setup(iw, ih, ortho=span, ground=ground)
    cam = bpy.context.scene.camera
    cam.location = (cam.location[0], cam.location[1] + zoff * 0.5, cam.location[2] + zoff * 0.866)
    M = B.std_mats(); m = B.Model(); build(m, M)
    m.root.scale = (scale, scale, scale)
    m.root.rotation_euler = (0, 0, math.radians(yaw))
    B.render_to(os.path.join(d, '0000.png'))
    job(sheet, iw, ih, 1, kind='icon')

def do_vehicle(vid):
    B.btex.FLAGS.update(panels=True, livery=FAC(vid))
    try: _do_vehicle(vid)
    finally: B.btex.FLAGS.update(panels=False, livery=None)

def _do_vehicle(vid):
    sz, tur = A.VEHICLES[vid]
    body, turret = MD.VEH[vid]
    fac = FAC(vid)
    def bodyd(m, M):
        body(m, M); D.vehicle(m, M, fac, turret=bool(tur))
    render_facings(vid, sz, sz, bodyd, scale=US)
    if tur:
        dz = -0.125 if vid == 'intc' else 0.0
        ts = A.TURRET_SIZE[vid]
        render_facings(vid + '-turret', ts, ts, lambda m, M: (turret(m, M, dz) if vid == 'intc' else turret(m, M)), ground=False, scale=US)
    def both(m, M):
        bodyd(m, M)
        if turret and vid != 'bike': turret(m, M)
    render_facings(vid + '.husk', sz, sz, both, override=charred(), scale=US)
    render_icon(vid + '-icon', both, sz / 24 * 0.95, zoff=0.12 * US, scale=US)

def do_aircraft(aid):
    B.btex.FLAGS.update(panels=True, livery=FAC(aid))
    try: _do_aircraft(aid)
    finally: B.btex.FLAGS.update(panels=False, livery=None)

def _do_aircraft(aid):
    sz = A.AIRCRAFT[aid]
    def bd(m, M):
        MD.AIR[aid](m, M); D.vehicle(m, M, FAC(aid), aircraft=True)
        if aid == 'pdrone': D.searchlight(m, M)
    def bi(m, M):
        MD.AIR[aid](m, M); D.vehicle(m, M, FAC(aid), aircraft=True)
    render_facings(aid, sz, sz, bd, ground=False, scale=US)
    render_icon(aid + '-icon', bi, sz / 24 * 0.85, scale=US)

def do_infantry(iid):
    # 0.2.1: brighter cool rim/fill so small infantry read against dark streets
    fl = bpy.data.lights['fill']; old = fl.energy; fl.energy = 2.2
    try: _do_infantry(iid)
    finally: fl.energy = old

def _do_infantry(iid):
    d = out_dir(iid)
    k = 0
    def frame(pose, t, fac):
        nonlocal k
        setup(A.INF_SIZE, A.INF_SIZE)
        M = B.std_mats(); m = B.Model(); MD.infantry(m, M, iid, pose, t)
        m.root.scale = (1.15 * US, 1.15 * US, 1.15 * US)
        m.root.rotation_euler = (0, 0, math.radians(fac * 45))
        B.render_to(os.path.join(d, '%04d.png' % k)); k += 1
    for f in range(8): frame('stand', 0, f)
    for f in range(8):
        for i in range(4): frame('run', i / 4, f)
    for f in range(8):
        for i in range(2): frame('shoot', i / 2 + 0.01, f)
    for i in range(6): frame('die1', i / 5, 5)
    for i in range(6): frame('die2', i / 5, 3)
    frame('crushed', 1, 5)
    job(iid, A.INF_SIZE, A.INF_SIZE, k)
    render_icon(iid + '-icon', lambda m, M: MD.infantry(m, M, iid, 'stand', 0), 0.75 * US, yaw=160, zoff=0.25 * US, scale=US)

def do_building(bid):
    w, h, height, zs = A.BUILDINGS[bid]
    W, H, cy = A.building_geom(bid)
    d = out_dir(bid)
    fac = 'police' if bid[0] == 'p' else 'hackers'
    def build(m, M):
        MD.building(m, M, bid, w, h, fac)
        D.faction(m, M, bid, w, h, fac, zs)
        m.root.scale = (1, 1, zs)
        m.root.rotation_euler = (0, 0, math.radians(-45))
    for k in range(2 + A.MAKE_FRAMES):
        setup(W, H, anchor_px=cy)
        M = B.std_mats(); m = B.Model(); build(m, M)
        if k == 1:
            dim_emission(list(m.root.children_recursive))
            for i in range(5):
                m.box(((i * 0.37) % w - w / 2 + 0.2, ((i * 0.61) % h) - h / 2 + 0.2, 0.08), (0.18, 0.12, 0.08), charred(), 0, rot=(0, 0, i * 40))
        if k >= 2:
            s = (k - 1) / A.MAKE_FRAMES
            m.root.scale = (0.6 + 0.4 * s, 0.6 + 0.4 * s, max(0.03, s) * zs)
        B.render_to(os.path.join(d, '%04d.png' % k))
    job(bid, W, H, 2 + A.MAKE_FRAMES)
    if bid in A.DEF_TURRETS:
        ts = A.DEF_TURRETS[bid]
        render_facings(bid + '-turret', ts, ts, lambda m, M: MD.def_turret(m, M, bid), ground=False)
    def both(m, M):
        build(m, M)
        if bid in A.DEF_TURRETS: MD.def_turret(m, M, bid)
    span = max((w + h) * 0.75, height * 0.9) + 0.3
    render_icon(bid + '-icon', both, span, yaw=0, zoff=height * 0.42, ground=False)

def do_city(cid):
    bpy.data.objects['ground'].hide_render = True
    w, h, height = A.CITY[cid]
    W, H, cy = A.building_geom(cid)
    d = out_dir(cid)
    seed = sum(ord(c) * (i + 3) for i, c in enumerate(cid))
    for k in range(2):
        setup(W, H, anchor_px=cy, ground=False)
        M = B.std_mats(); m = B.Model(); MD.skyscraper(m, M, w, h, height, seed); D.city(m, M, w, h, height, seed)
        m.root.rotation_euler = (0, 0, math.radians(-45))
        if k == 1: dim_emission(list(m.root.children_recursive))
        B.render_to(os.path.join(d, '%04d.png' % k))
    job(cid, W, H, 2)

def do_dterm():
    d = out_dir('dterm')
    for k in range(7):
        setup(56, 72, ground=True)
        M = B.std_mats(); m = B.Model()
        m.box((0, 0, 0.04), (0.8, 0.8, 0.08), M['concrete'], 0.01)
        m.box((0, 0, 0.5), (0.36, 0.36, 0.84), M['body'], 0.02)
        m.box((0, -0.185, 0.62), (0.26, 0.01, 0.3), M['screen'], 0)
        for j in range(4): m.box((0.185, -0.1 + j * 0.07, 0.35), (0.01, 0.04, 0.3), M['cyan'], 0)
        m.box((0, 0, 0.95), (0.42, 0.42, 0.06), M['dark'], 0.01)
        g = B.mat('dglow%d' % k, (0.1, 0.5, 1), 0, 0.3, emit=(0.15, 0.6, 1), estr=(1.5 + k * 1.2) if k else 1.5)
        m.box((0, 0, 1.0), (0.3, 0.3, 0.02), g, 0)
        m.root.rotation_euler = (0, 0, math.radians(-45))
        B.render_to(os.path.join(d, '%04d.png' % k))
    job('dterm', 56, 72, 7)

B.reset()
bpy.data.lights["sun"].energy = 2.2
bpy.data.objects["sun"].rotation_euler = (math.radians(28), 0, math.radians(135))
for a in args:
    if a in A.VEHICLES: do_vehicle(a)
    elif a in A.AIRCRAFT: do_aircraft(a)
    elif a in A.INFANTRY: do_infantry(a)
    elif a in A.BUILDINGS: do_building(a)
    elif a in A.CITY: do_city(a)
    elif a == 'dterm': do_dterm()
    for j in JOBS: open(os.path.join(TMP, j['sheet'], 'job.json'), 'w').write(json.dumps(j))
    JOBS.clear()
    print('RENDERED', a, flush=True)
