# Neon Precinct 0.3.0 detail layer: added on top of the 0.2.x low-poly models (all procedural/original).
# Vehicles: team-glow flank stripes, head/tail lights, push bars, big police lightbars, MPD roof shields,
# hacker underglow, roof racks, antennas, vents.  Buildings: parapets, dense roof plant, ledges, billboards,
# faction emblems (blue MPD shield, magenta skull).
import bpy, math, random, bmesh
from mathutils import Vector

def bbox(m):
    bpy.context.view_layer.update()
    inv = m.root.matrix_world.inverted()
    mn = [1e9] * 3; mx = [-1e9] * 3
    for o in m.root.children_recursive:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            p = inv @ o.matrix_world @ Vector(c)
            for i in range(3): mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    return mn, mx

def bbox_main(m):
    """bbox of the biggest mesh part (the hull), so legs/rotors don't push details outwards."""
    bpy.context.view_layer.update()
    inv = m.root.matrix_world.inverted(); best = None
    for o in m.root.children_recursive:
        if o.type != 'MESH': continue
        ps = [inv @ o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = [min(p[i] for p in ps) for i in range(3)]; mx = [max(p[i] for p in ps) for i in range(3)]
        v = (mx[0] - mn[0]) * (mx[1] - mn[1]) * max(0.02, mx[2] - mn[2])
        if best is None or v > best[0]: best = (v, mn, mx)
    return best[1], best[2]

def plate(m, pts, c, face, mat, th=0.01, zs=1.0):
    """Flat emblem from a 2D outline (x right, y up), stuck on face 'S' (-Y) or 'E' (+X) at centre c."""
    me = bpy.data.meshes.new('plate'); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, y / zs)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for e in r['geom']:
        if isinstance(e, bmesh.types.BMVert): e.co.y += th
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('plate', me); bpy.context.scene.collection.objects.link(o)
    o.location = c
    o.rotation_euler = (0, 0, 0) if face == 'S' else (0, 0, math.radians(90))
    return m._add(o, mat, 0)

def text(m, s, c, face, size, mat, zs=1.0, ext=0.004):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = ext
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o)
    o.location = c; o.scale = (1, 1 / zs, 1) if False else (1, 1, 1)
    o.rotation_euler = (math.radians(90), 0, 0) if face == 'S' else (math.radians(90), 0, math.radians(90))
    o.scale = (1, 1 / zs, 1)
    return m._add(o, mat, 0)

SHIELD = [(-0.5, 0.55), (0.5, 0.55), (0.5, 0.05), (0.32, -0.32), (0, -0.6), (-0.32, -0.32), (-0.5, 0.05)]
def emat(name, col, strength):
    import blib as B
    return B.mat(name, col, 0, 0.5, emit=col, estr=strength)
def shield(m, M, c, face, s, zs=1.0):
    o = lambda k: (c[0] + (k if face == 'E' else 0), c[1] - (k if face == 'S' else 0), c[2])
    plate(m, [(x * s * 1.15, y * s * 1.15) for x, y in SHIELD], o(0.02), face, emat('shieldrim', (0.75, 0.85, 1.0), 2.5), 0.006, zs)
    plate(m, [(x * s, y * s) for x, y in SHIELD], o(0.028), face, emat('shieldblue', (0.04, 0.2, 1.0), 2.2), 0.006, zs)
    text(m, 'MPD', (o(0.036)[0], o(0.036)[1], c[2] + s * 0.12 / zs), face, s * 0.5, emat('shieldtxt', (1, 1, 1), 3.0), zs, 0.002)

def skull(m, M, c, face, s, zs=1.0):
    dk = M['dark']; d = lambda k: (c[0] + (k + 0.016 if face == 'E' else 0), c[1] - (k + 0.016 if face == 'S' else 0), c[2])
    plate(m, [(math.cos(a) * s * 0.55, math.sin(a) * s * 0.5 + s * 0.12) for a in [i * 2 * math.pi / 20 for i in range(20)]], d(0.004), face, M['magenta'], 0.006, zs)
    plate(m, [(-s * 0.28, -s * 0.28), (s * 0.28, -s * 0.28), (s * 0.28, -s * 0.55), (-s * 0.28, -s * 0.55)], d(0.004), face, M['magenta'], 0.006, zs)
    for ex in (-0.21, 0.21):
        plate(m, [(ex * s + math.cos(a) * s * 0.15, s * 0.08 + math.sin(a) * s * 0.15) for a in [i * 2 * math.pi / 12 for i in range(12)]], d(0.012), face, dk, 0.004, zs)
    plate(m, [(-s * 0.05, -s * 0.18), (s * 0.05, -s * 0.18), (0, -s * 0.05)], d(0.012), face, dk, 0.004, zs)
    for k in range(-2, 3): plate(m, [(k * s * 0.1 - s * 0.02, -s * 0.32), (k * s * 0.1 + s * 0.02, -s * 0.32), (k * s * 0.1 + s * 0.02, -s * 0.52), (k * s * 0.1 - s * 0.02, -s * 0.52)], d(0.012), face, dk, 0.004, zs)

# ---------------- vehicles (+Y forward) ----------------
def big_lightbar(m, M, cx, cy, z, w):
    m.box((cx, cy, z), (w, 0.075, 0.025), M['dark'], 0.004)
    m.box((cx - w * 0.27, cy, z + 0.022), (w * 0.44, 0.07, 0.03), M['red'], 0)
    m.box((cx + w * 0.27, cy, z + 0.022), (w * 0.44, 0.07, 0.03), M['blue'], 0)
    m.box((cx, cy, z + 0.022), (w * 0.08, 0.07, 0.03), M['white'], 0)

def vehicle(m, M, fac, turret=False, aircraft=False):
    (x0, y0, z0), (x1, y1, z1) = bbox_main(m)
    W, L, H = x1 - x0, y1 - y0, z1 - z0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zl = z0 + H * (0.55 if aircraft else 0.42)
    # glowing team-colour flank stripes (recoloured in-engine)
    for s in (-1, 1):
        m.box((cx + s * (W / 2 + 0.006), cy, zl), (0.01, L * 0.74, 0.03), M['teamglow'], 0)
    if aircraft:
        for s in (-1, 1): m.sphere((cx + s * W * 0.48, cy, zl), 0.025, M['red'] if s < 0 else M['cyan'], seg=6)
        m.sphere((cx, y0 + 0.02, zl), 0.02, M['white'], seg=6)
        return
    for s in (-1, 1):
        m.box((cx + s * W * 0.3, y1 + 0.006, z0 + H * 0.38), (W * 0.18, 0.012, 0.035), M['white'], 0)
        m.box((cx + s * W * 0.33, y0 - 0.006, z0 + H * 0.4), (W * 0.16, 0.012, 0.03), M['red'], 0)
    # roof vents / panels
    m.box((cx - W * 0.18, cy - L * 0.25, z1 + 0.008), (W * 0.22, L * 0.14, 0.018), M['steel'], 0.003)
    if fac == 'police':
        m.box((cx, y1 + 0.035, z0 + H * 0.3), (W * 0.82, 0.03, 0.06), M['steel'], 0.006)          # push bar
        for s in (-1, 1): m.box((cx + s * W * 0.3, y1 + 0.02, z0 + H * 0.3), (0.025, 0.05, 0.1), M['steel'], 0)
        if not turret: big_lightbar(m, M, cx, cy + L * 0.12, z1 + 0.012, W * 0.72)
        shield(m, M, (cx + W / 2 + 0.002, cy - L * 0.05, zl + H * 0.18), 'E', min(0.14, H * 0.5))
        m.cyl((cx + W * 0.35, cy - L * 0.35, z1 + 0.15), 0.006, 0.3, M['steel'], verts=4)
        m.box((cx, y0 - 0.008, z0 + H * 0.62), (W * 0.5, 0.01, 0.03), M['blue'], 0)
    else:
        for s in (-1, 1): m.box((cx + s * W * 0.44, cy, z0 + 0.02), (0.02, L * 0.8, 0.012), M['magenta'], 0)  # underglow
        m.box((cx, y1 - 0.01, z0 + 0.02), (W * 0.8, 0.02, 0.012), M['magenta'], 0)
        if not turret:
            for s in (-1, 1): m.box((cx + s * W * 0.32, cy, z1 + 0.03), (0.02, L * 0.5, 0.02), M['steel'], 0)   # roof rack
            m.box((cx, cy, z1 + 0.045), (W * 0.64, 0.02, 0.012), M['cyan'], 0)
            m.cyl((cx - W * 0.2, cy - L * 0.3, z1 + 0.06), 0.045, 0.01, M['steel'], verts=10, rot=(50, 0, 20))
        m.cyl((cx + W * 0.3, cy - L * 0.38, z1 + 0.18), 0.006, 0.36, M['steel'], verts=4)
        m.sphere((cx + W * 0.3, cy - L * 0.38, z1 + 0.37), 0.015, M['magenta'], seg=6)
        skull(m, M, (cx + W / 2 + 0.002, cy - L * 0.05, zl + H * 0.15), 'E', min(0.14, H * 0.5))

def searchlight(m, M, length=0.95, spread=0.28):
    """Translucent searchlight cone from a drone/heli down-forward (baked into the sprite)."""
    mat = bpy.data.materials.get('beam030')
    if mat is None:
        mat = bpy.data.materials.new('beam030'); mat.use_nodes = True; nt = mat.node_tree.nodes; lk = mat.node_tree.links
        for n in list(nt): nt.remove(n)
        out = nt.new('ShaderNodeOutputMaterial'); e = nt.new('ShaderNodeEmission'); t = nt.new('ShaderNodeBsdfTransparent'); a = nt.new('ShaderNodeMixShader')
        e.inputs[0].default_value = (0.55, 0.78, 1.0, 1); e.inputs[1].default_value = 2.4
        a.inputs[0].default_value = 0.16
        lk.new(t.outputs[0], a.inputs[1]); lk.new(e.outputs[0], a.inputs[2]); lk.new(a.outputs[0], out.inputs[0])
        mat.blend_method = 'BLEND' if hasattr(mat, 'blend_method') else None
    src = Vector((0, 0.15, 0)); dst = Vector((0, length * 0.55, -length)); d = dst - src
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.02, radius2=spread, depth=d.length, location=(src + dst) / 2)
    c = bpy.context.active_object; c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    m._add(c, mat, 0)
    m.sphere((0, 0.15, 0), 0.03, M['white'], seg=6)

# ---------------- buildings ----------------
SLOGANS_P = ('SAFETY', 'OBEY', 'MPD', 'ORDER')
SLOGANS_H = ('WAKE UP', 'FREE NET', '404', 'HACK')
SHOPS = ('NOODLE', 'RAMEN', 'HOTEL', '24H', 'BAR', 'CLINIC')

def roof_plant(m, M, r, cx, cy, sx, sy, z, dense=1.0):
    # parapet ring
    for s in (-1, 1):
        m.box((cx, cy + s * sy / 2, z + 0.025), (sx, 0.02, 0.05), M['concrete'], 0)
        m.box((cx + s * sx / 2, cy, z + 0.025), (0.02, sy, 0.05), M['concrete'], 0)
    n = int((3 + sx * sy * 10) * dense)
    for _ in range(n):
        k = r.random(); ax = cx + r.uniform(-sx * 0.4, sx * 0.4); ay = cy + r.uniform(-sy * 0.4, sy * 0.4)
        if k < 0.45:
            a, b = r.uniform(0.05, 0.12), r.uniform(0.04, 0.09)
            m.box((ax, ay, z + 0.03), (a, b, 0.06), M['steel'], 0.004)
            m.cyl((ax, ay, z + 0.062), min(a, b) * 0.35, 0.006, M['dark'], verts=8)
        elif k < 0.6:
            m.box((ax, ay, z + 0.015), (r.uniform(0.15, 0.3), 0.012, 0.012), M['steel'], 0)   # pipe
        elif k < 0.72:
            m.cyl((ax, ay, z + 0.05), 0.03, 0.1, M['dark'], verts=8)                           # vent stack
        elif k < 0.8:
            m.box((ax, ay, z + 0.004), (0.12, 0.08, 0.008), M['dimwin'], 0, rot=(0, 15, 0))     # skylight/solar
        elif k < 0.88:
            m.box((ax, ay, z + 0.06), (0.1, 0.1, 0.12), M['roof'], 0.004)                       # stair housing
            m.box((ax, ay - 0.051, z + 0.05), (0.04, 0.004, 0.07), M['warm'], 0)
        else:
            h = r.uniform(0.2, 0.5); m.cyl((ax, ay, z + h / 2), 0.006, h, M['steel'], verts=4)
            m.sphere((ax, ay, z + h), 0.012, M['red'], seg=6)

def billboard(m, M, r, cx, y, z, w, hgt, kind):
    col = {'p': 'blue', 'h': 'magenta', 's': r.choice(('amber', 'cyan', 'magenta', 'red'))}[kind]
    for s in (-1, 1): m.box((cx + s * w * 0.4, y + 0.03, z - 0.08), (0.012, 0.012, 0.16), M['steel'], 0)
    m.box((cx, y + 0.012, z + hgt / 2), (w + 0.03, 0.02, hgt + 0.03), M['dark'], 0)
    m.box((cx, y - 0.0, z + hgt / 2), (w, 0.006, hgt), M[col], 0)
    word = r.choice({'p': SLOGANS_P, 'h': SLOGANS_H, 's': SHOPS}[kind])
    tm = M['white'] if kind != 'h' else M['dark']
    o = text(m, word, (cx, y - 0.006, z + hgt * 0.5), 'S', min(hgt * 0.55, w / max(3, len(word)) * 1.5), tm, 1.0, 0.002)

def city(m, M, w, h, height, seed):
    """Extra detail for MD.skyscraper (call after it). Footprint centred on origin, visible faces S (-Y) and E (+X)."""
    r = random.Random(seed * 7 + 3)
    (x0, y0, z0), (x1, y1, z1) = bbox(m)
    tw, th = min(w - 0.3, x1 - x0), min(h - 0.3, y1 - y0)
    z1 = height
    roof_plant(m, M, r, 0, 0, tw * 0.5, th * 0.5, height + 0.08, 1.0)
    # horizontal ledges every ~0.65 cells on both visible faces
    # AC boxes hanging off windows
    for _ in range(int(height * 2)):
        zz = r.uniform(0.5, max(0.6, z1 - 0.2))
        if r.random() < 0.5: m.box((r.uniform(-tw * 0.4, tw * 0.4), -th / 2 - 0.02, zz), (0.05, 0.03, 0.035), M['steel'], 0.003)
        else: m.box((tw / 2 + 0.02, r.uniform(-th * 0.4, th * 0.4), zz), (0.03, 0.05, 0.035), M['steel'], 0.003)
    # rooftop billboard on big blocks
    if w >= 2 and h >= 2 and r.random() < 0.55:
        kind = r.choice(('p', 'h', 's', 's'))
        billboard(m, M, r, 0, -th * 0.25, z1 + 0.02, min(1.2, tw * 0.8), 0.32, kind)
    elif height > 2 and r.random() < 0.5:
        word = r.choice(SHOPS)
        m.box((0.0, -th / 2 - 0.02, 0.35), (min(0.6, tw * 0.6), 0.01, 0.1), M['dark'], 0)
        text(m, word, (0.0, -th / 2 - 0.028, 0.35), 'S', 0.07, M[r.choice(('amber', 'cyan', 'magenta'))], 1.0, 0.002)

def faction(m, M, bid, w, h, fac, zs):
    """Emblems and roof plant for faction buildings (model space before root z-scale zs)."""
    r = random.Random(sum(map(ord, bid)))
    (x0, y0, z0), (x1, y1, z1) = bbox(m)
    if bid in ('phq', 'hhq'):
        # emblem on the tall block's S face (block at x 0.4, y 0.3, size 1.1 x 1.0, z 0.75..)
        top = z1
        c = (0.4, 0.3 - 0.5, 0.75 + 0.8)
        if fac == 'police': shield(m, M, c, 'S', 0.75, zs)
        else: skull(m, M, c, 'S', 0.8, zs)
        c2 = (0.4 + 0.55, 0.3, 0.75 + 0.95)
        if fac == 'police': shield(m, M, c2, 'E', 0.45, zs)
        else: skull(m, M, c2, 'E', 0.5, zs)
        roof_plant(m, M, r, 0.4, 0.3, 1.0, 0.9, 0.75 + (1.4 if fac == 'police' else 1.2), 1.2)
    else:
        if bid in ('pbar', 'hsafe', 'pdepot', 'hden', 'pmotor', 'hchop', 'plab', 'hfarm'):
            c = ((x0 + x1) / 2 + (x1 - x0) * 0.25, y0 - 0.002, z0 + (z1 - z0) * 0.6)
            if fac == 'police': shield(m, M, c, 'S', 0.28, zs)
            else: skull(m, M, c, 'S', 0.3, zs)
