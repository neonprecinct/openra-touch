# Blender helper library for Neon Precinct sprite renders.
import bpy, math, os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
import btex
TEX = True
from mathutils import Vector, Matrix

PX_PER_CELL = 24
SS = 2  # supersample factor

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 1
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.filter_size = 1.2
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 8
    w = bpy.data.worlds.new('w'); sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.04, 0.07, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    # sun from north-west, above
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(3)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(40), 0, math.radians(135))
    # rim/fill light from south-east, cool
    fill = bpy.data.lights.new('fill', 'SUN'); fill.energy = 0.6; fill.color = (0.5, 0.6, 1.0)
    fo = bpy.data.objects.new('fill', fill); sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(60), 0, math.radians(-45))
    fill.cycles.cast_shadow = False if hasattr(fill.cycles,'cast_shadow') else None
    # 0.3.0 rim lights from behind: cool cyan back-left, magenta back-right (no shadows)
    for nm, col, az, en in (('rimc', (0.25, 0.7, 1.0), 180 - 40, 1.4), ('rimm', (1.0, 0.25, 0.85), 180 + 40, 1.0)):
        L = bpy.data.lights.new(nm, 'SUN'); L.energy = en; L.color = col; L.angle = math.radians(4)
        L.use_shadow = False
        o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.rotation_euler = (math.radians(70), 0, math.radians(az))
    # shadow catcher
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    g = bpy.context.active_object; g.name = 'ground'
    g.is_shadow_catcher = True
    MAT.clear(); btex.ROOT_TC.clear(); TEXED.clear()
    if TEX: btex.neon_world(w, 0.45)
    return sc

def camera(final_w, final_h):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
    cam.sensor_fit = 'HORIZONTAL'
    cam.ortho_scale = final_w / PX_PER_CELL
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
    d = 30
    co.location = (0, -d * math.sin(math.radians(45)), d * math.cos(math.radians(45)))
    co.rotation_euler = (math.radians(45), 0, 0)
    sc.camera = co
    cam.clip_start = 0.1; cam.clip_end = 100
    sc.render.resolution_x = final_w * SS
    sc.render.resolution_y = max(2, round(final_h * SS * math.cos(math.radians(45))))
    sc.render.resolution_percentage = 100
    return co

MAT = {}
def mat(name, color=(0.1,0.1,0.1), metal=0.3, rough=0.5, emit=None, estr=0.0, alpha=1.0):
    key = name
    if key in MAT: return MAT[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    MAT[key] = m
    return m

def std_mats():
    d = dict(
        body=mat('body', (0.055, 0.06, 0.075), 0.55, 0.45),
        dark=mat('dark', (0.02, 0.022, 0.028), 0.4, 0.6),
        steel=mat('steel', (0.16, 0.17, 0.2), 0.8, 0.35),
        # TEAM: pure green hue ~0.33, high saturation. Shifted to player color in-engine.
        team=mat('team', (0.02, 0.62, 0.03), 0.0, 0.6, emit=(0.02, 0.62, 0.03), estr=0.35),
        teamglow=mat('teamglow', (0.03, 0.9, 0.05), 0.0, 0.4, emit=(0.03, 0.9, 0.05), estr=3.0),
        glass=mat('glass', (0.02, 0.03, 0.05), 0.0, 0.1),
        white=mat('white', (1, 1, 1), 0, 0.5, emit=(1, 0.97, 0.9), estr=6.0),
        red=mat('red', (1, 0.05, 0.05), 0, 0.5, emit=(1, 0.05, 0.05), estr=5.0),
        blue=mat('blue', (0.1, 0.3, 1), 0, 0.5, emit=(0.1, 0.35, 1), estr=5.0),
        magenta=mat('magenta', (0.8, 0.05, 0.9), 0, 0.5, emit=(0.85, 0.05, 1), estr=5.0),
        cyan=mat('cyan', (0.05, 0.6, 1), 0, 0.5, emit=(0.05, 0.6, 1), estr=4.0),
        amber=mat('amber', (1, 0.55, 0.05), 0, 0.5, emit=(1, 0.5, 0.05), estr=5.0),
        concrete=mat('concrete', (0.12, 0.12, 0.13), 0.0, 0.8),
        roof=mat('roof', (0.07, 0.075, 0.09), 0.2, 0.7),
        tire=mat('tire', (0.015, 0.015, 0.015), 0.0, 0.9),
        skin=mat('skin', (0.45, 0.3, 0.22), 0.0, 0.6),
        cloth=mat('cloth', (0.04, 0.04, 0.05), 0.0, 0.8),
        screen=mat('screen', (0.1, 0.5, 1), 0, 0.3, emit=(0.15, 0.55, 1), estr=3.0),
        warm=mat('warm', (1, 0.75, 0.45), 0, 0.5, emit=(1, 0.72, 0.42), estr=2.6),
        dimwin=mat('dimwin', (0.2, 0.35, 0.6), 0, 0.4, emit=(0.25, 0.45, 0.8), estr=1.1),
    )
    if TEX: _texify(d)
    return d

TEXED = set()
def _texify(d):
    F = btex.FLAGS
    def once(key, fn):
        if key in TEXED: return
        TEXED.add(key); fn()
    once('body', lambda: btex.weathered_metal(d['body'], (0.055, 0.06, 0.075), 0.45))
    once('dark', lambda: btex.weathered_metal(d['dark'], (0.02, 0.022, 0.028), 0.6, wear=0.4))
    once('steel', lambda: btex.weathered_metal(d['steel'], (0.16, 0.17, 0.2), 0.35, wear=0.8))
    once('roof', lambda: btex.weathered_concrete(d['roof'], (0.07, 0.075, 0.09), 0.7))
    once('concrete', lambda: btex.weathered_concrete(d['concrete'], (0.12, 0.12, 0.13), 0.8))
    once('cloth', lambda: btex.cloth(d['cloth'], (0.04, 0.04, 0.05), 0.8))
    if F['panels']:
        key = 'vbody_' + str(F['livery'])
        if key not in MAT:
            m = mat(key, (0.055, 0.06, 0.075), 0.55, 0.45)
            btex.weathered_metal(m, (0.055, 0.06, 0.075), 0.45, panels=True, livery=F['livery'])
        d['body'] = MAT[key]
        if 'vsteel' not in MAT:
            m = mat('vsteel', (0.16, 0.17, 0.2), 0.8, 0.35)
            btex.weathered_metal(m, (0.16, 0.17, 0.2), 0.35, panels=True, wear=0.9)
        d['steel'] = MAT['vsteel']
        if F['livery'] == 'police':
            if 'vsteel_p' not in MAT:
                m = mat('vsteel_p', (0.16, 0.17, 0.2), 0.8, 0.35)
                btex.weathered_metal(m, (0.16, 0.17, 0.2), 0.35, panels=True, livery='police', wear=0.9)
            d['steel'] = MAT['vsteel_p']

class Model:
    """Collects parts under one root empty so we can rotate/animate as a whole."""
    def __init__(self, name='model'):
        self.root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(self.root)
        btex.bind_root(self.root)
    def _add(self, o, m, bevel=0.0):
        o.data.materials.clear(); o.data.materials.append(m)
        if bevel > 0:
            bm = o.modifiers.new('bev', 'BEVEL'); bm.width = bevel; bm.segments = 1
        o.parent = self.root
        return o
    def box(self, c, s, m, bevel=0.02, rot=(0,0,0), parent=None):
        bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=[math.radians(a) for a in rot])
        o = bpy.context.active_object; o.scale = s
        o = self._add(o, m, bevel)
        if parent is not None: o.parent = parent
        return o
    def cyl(self, c, r, h, m, axis='z', verts=12, bevel=0.0, rot=None, parent=None, r2=None):
        rr = {'z': (0,0,0), 'x': (0,90,0), 'y': (90,0,0)}[axis] if rot is None else rot
        if r2 is None:
            bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=c, rotation=[math.radians(a) for a in rr])
        else:
            bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=h, location=c, rotation=[math.radians(a) for a in rr])
        o = bpy.context.active_object
        o = self._add(o, m, bevel)
        if parent is not None: o.parent = parent
        return o
    def sphere(self, c, r, m, parent=None, seg=12, scale=(1,1,1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(4,seg//2), radius=r, location=c)
        o = bpy.context.active_object; o.scale = scale
        for p in o.data.polygons: p.use_smooth = True
        o = self._add(o, m)
        if parent is not None: o.parent = parent
        return o
    def empty(self, c=(0,0,0), parent=None):
        e = bpy.data.objects.new('e', None); bpy.context.scene.collection.objects.link(e)
        e.location = c; e.parent = parent if parent is not None else self.root
        return e

def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def clear_models():
    for o in list(bpy.context.scene.objects):
        if o.type in ('MESH', 'EMPTY', 'FONT', 'CURVE') and o.name != 'ground':
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0: bpy.data.meshes.remove(me)


# ---- TS-style isometric camera: true 2:1 dimetric (elevation 30 deg). A cell diamond is 48x24 px.
ISO_PX = 48 / math.sqrt(2)   # pixels per Blender unit horizontally
ISO_EL = math.radians(30)
def camera_iso(final_w, final_h, anchor_px=None, ss=None):
    """Ortho camera looking north (+Y) from 30 deg elevation; ground origin lands at row anchor_px (default centre)."""
    ss = ss or SS
    sc = bpy.context.scene
    co = sc.camera
    if co is None:
        cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
        co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
        cam.clip_start = 0.1; cam.clip_end = 200
    cam = co.data
    cam.sensor_fit = 'HORIZONTAL'
    cam.ortho_scale = final_w / ISO_PX
    d = 60
    s = 0.0 if anchor_px is None else (anchor_px - final_h / 2) / ISO_PX
    up = (0, math.sin(ISO_EL), math.cos(ISO_EL))
    co.location = (0, -d * math.cos(ISO_EL) + up[1] * s, d * math.sin(ISO_EL) + up[2] * s)
    co.rotation_euler = (math.radians(90) - ISO_EL, 0, 0)
    sc.render.resolution_x = final_w * ss
    sc.render.resolution_y = final_h * ss
    sc.render.resolution_percentage = 100
    return co
