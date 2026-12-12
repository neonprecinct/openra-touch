# Neon Precinct 0.2.1 procedural surface materials (Cycles node trees, no image textures, all original/CC0).
# Weathering: noise grime, AO crevice dirt, bevel-based edge wear, vertical rain streaks, panel lines,
# police livery band, hacker graffiti, asphalt cracks/patches/puddles, paver seams, canal ripples.
# Texture coordinates are taken in the model root's space (bind_root) so detail sticks to a vehicle as it turns.
import bpy, math
ROOT_TC = []   # TexCoord nodes to re-point at the current model root
FLAGS = dict(panels=False, livery=None)   # livery: None / 'police' / 'hackers'

def bind_root(root):
    for n in ROOT_TC:
        try: n.object = root
        except ReferenceError: pass

class NT:
    def __init__(self, m):
        self.t = m.node_tree; self.n = self.t.nodes; self.l = self.t.links
        self.b = self.n['Principled BSDF']
        tc = self.n.new('ShaderNodeTexCoord'); ROOT_TC.append(tc); self.tc = tc
        self.co = tc.outputs['Object']
    def node(self, kind, **props):
        x = self.n.new(kind)
        for k, v in props.items():
            if k.startswith('in_'): x.inputs[k[3:].replace('_', ' ')].default_value = v
            else: setattr(x, k, v)
        return x
    def link(self, a, b): self.l.new(a, b)
    def scaled(self, sx, sy=None, sz=None):
        mp = self.node('ShaderNodeMapping'); self.link(self.co, mp.inputs['Vector'])
        mp.inputs['Scale'].default_value = (sx, sy if sy is not None else sx, sz if sz is not None else sx)
        return mp.outputs['Vector']
    def noise(self, vec, scale, detail=6.0, rough=0.6):
        x = self.node('ShaderNodeTexNoise', in_Scale=scale, in_Detail=detail, in_Roughness=rough); self.link(vec, x.inputs['Vector']); return x.outputs['Fac']
    def ramp(self, fac, a, b, ca=(0, 0, 0, 1), cb=(1, 1, 1, 1)):
        r = self.node('ShaderNodeValToRGB'); self.link(fac, r.inputs['Fac'])
        e = r.color_ramp.elements; e[0].position = a; e[1].position = b; e[0].color = ca; e[1].color = cb
        return r.outputs['Color']
    def math(self, op, a, b=None, clamp=False):
        x = self.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: self.link(v, x.inputs[i])
        return x.outputs[0]
    def mix(self, fac, a, b, blend='MIX'):
        x = self.node('ShaderNodeMix', data_type='RGBA', blend_type=blend, clamp_result=True)
        for slot, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, (int, float)): x.inputs[slot].default_value = v
            elif isinstance(v, tuple): x.inputs[slot].default_value = v
            else: self.link(v, x.inputs[slot])
        return x.outputs[2]
    def ao(self, dist=0.15):
        x = self.node('ShaderNodeAmbientOcclusion', samples=8, only_local=True, in_Distance=dist); return x.outputs['AO']
    def edge(self, radius=0.02, gain=6.0):
        bv = self.node('ShaderNodeBevel', samples=6, in_Radius=radius)
        g = self.node('ShaderNodeNewGeometry')
        d = self.node('ShaderNodeVectorMath', operation='DOT_PRODUCT'); self.link(bv.outputs['Normal'], d.inputs[0]); self.link(g.outputs['Normal'], d.inputs[1])
        return self.math('MULTIPLY', self.math('SUBTRACT', 1.0, d.outputs['Value']), gain, clamp=True)
    def zsep(self):
        s = self.node('ShaderNodeSeparateXYZ'); self.link(self.co, s.inputs['Vector']); return s
    def bump(self, h, strength=0.15, dist=0.02):
        bp = self.node('ShaderNodeBump', in_Strength=strength, in_Distance=dist); self.link(h, bp.inputs['Height'])
        self.link(bp.outputs['Normal'], self.b.inputs['Normal'])
    def out(self, col, rough=None):
        self.link(col, self.b.inputs['Base Color'])
        if rough is not None: self.link(rough, self.b.inputs['Roughness'])

def _c(c, k=1.0, add=0.0): return (min(1, c[0] * k + add), min(1, c[1] * k + add), min(1, c[2] * k + add), 1)

def weathered_metal(m, base, rough, panels=False, livery=None, wear=0.6):
    t = NT(m)
    grime = t.ramp(t.noise(t.scaled(6), 6.0), 0.35, 0.75, _c(base, 0.55), _c(base, 1.15))
    ao = t.ao(0.12)
    col = t.mix(0.8, grime, t.mix(ao, _c(base, 0.35), (1, 1, 1, 1)), 'MULTIPLY')
    if panels:
        s = t.zsep()
        lines = None
        for ax, sc in ((s.outputs['X'], 4.0), (s.outputs['Y'], 3.0)):
            f = t.math('FRACT', t.math('MULTIPLY', ax, sc))
            ln = t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', f, 0.5)), 0.03)
            lines = ln if lines is None else t.math('MAXIMUM', lines, ln)
        col = t.mix(t.math('MULTIPLY', lines, 0.7), col, _c(base, 0.25))
        if livery == 'police':
            z = s.outputs['Z']
            band = t.math('MULTIPLY', t.math('GREATER_THAN', z, 0.15), t.math('LESS_THAN', z, 0.2))
            chk = t.node('ShaderNodeTexChecker', in_Scale=14.0); chk.inputs['Color1'].default_value = (0.75, 0.78, 0.85, 1); chk.inputs['Color2'].default_value = (0.02, 0.05, 0.2, 1)
            t.link(t.co, chk.inputs['Vector'])
            col = t.mix(band, col, chk.outputs['Color'])
        elif livery == 'hackers':
            z = t.zsep().outputs['Z']
            msk = t.math('MULTIPLY', t.math('GREATER_THAN', t.noise(t.scaled(2.2), 3.0, 0.5), 0.62), t.math('GREATER_THAN', z, 0.08))
            hue = t.node('ShaderNodeValToRGB'); t.link(t.noise(t.scaled(0.9), 1.0), hue.inputs['Fac'])
            el = hue.color_ramp.elements; el[0].position = 0.42; el[0].color = (0.9, 0.05, 0.75, 1); el[1].position = 0.58; el[1].color = (0.05, 0.75, 0.95, 1)
            el.new(0.5).color = (0.95, 0.75, 0.05, 1)
            hue.color_ramp.interpolation = 'CONSTANT'
            col = t.mix(t.math('MULTIPLY', msk, 0.85), col, hue.outputs['Color'])
    e = t.math('MULTIPLY', t.edge(0.018), t.math('GREATER_THAN', t.noise(t.scaled(14), 2.0), 0.45))
    col = t.mix(t.math('MULTIPLY', e, wear), col, _c(base, 2.2, 0.06))
    r = t.math('ADD', t.math('MULTIPLY', t.noise(t.scaled(9), 4.0), 0.35), rough - 0.17, clamp=True)
    t.out(col, r)
    t.bump(t.noise(t.scaled(40), 3.0), 0.06)

def weathered_concrete(m, base, rough):
    t = NT(m)
    blot = t.ramp(t.noise(t.scaled(4), 8.0, 0.65), 0.3, 0.7, _c(base, 0.7), _c(base, 1.25))
    streak = t.ramp(t.noise(t.scaled(18, 18, 1.2), 4.0), 0.45, 0.8, (1, 1, 1, 1), _c((0.55, 0.55, 0.55)))
    col = t.mix(1.0, blot, streak, 'MULTIPLY')
    col = t.mix(0.85, col, t.mix(t.ao(0.2), _c(base, 0.3), (1, 1, 1, 1)), 'MULTIPLY')
    t.out(col)
    t.bump(t.noise(t.scaled(60), 4.0), 0.12)

def cloth(m, base, rough):
    t = NT(m)
    col = t.ramp(t.noise(t.scaled(30), 4.0), 0.3, 0.7, _c(base, 0.75), _c(base, 1.35, 0.01))
    col = t.mix(0.7, col, t.mix(t.ao(0.05), _c(base, 0.4), (1, 1, 1, 1)), 'MULTIPLY')
    e = t.edge(0.01, 4.0)
    col = t.mix(t.math('MULTIPLY', e, 0.5), col, _c(base, 2.0, 0.05))   # light edge catch so silhouettes read
    t.out(col)

# ---- terrain
def asphalt(m, base):
    t = NT(m)
    s = t.zsep()
    patch = t.math('GREATER_THAN', t.noise(t.scaled(1.6), 2.0, 0.4), 0.58)
    col = t.mix(patch, _c(base), _c(base, 1.6, 0.004))
    col = t.mix(0.6, col, t.ramp(t.noise(t.scaled(22), 8.0, 0.7), 0.3, 0.7, _c((0.7, 0.7, 0.7)), (1.25, 1.25, 1.25, 1)), 'MULTIPLY')
    vor = t.node('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE', in_Scale=5.0); t.link(t.scaled(1.0, 1.0, 1.0), vor.inputs['Vector'])
    crack = t.math('MULTIPLY', t.math('LESS_THAN', vor.outputs['Distance'], 0.018), t.math('GREATER_THAN', t.noise(t.scaled(3), 2.0), 0.5))
    col = t.mix(crack, col, (0.004, 0.004, 0.005, 1))
    # puddles: kept off the tile border so neighbouring tiles join, glossy so they mirror the neon sky
    rad = t.math('SUBTRACT', 1.0, t.math('MULTIPLY', t.math('MAXIMUM', t.math('ABSOLUTE', s.outputs['X']), t.math('ABSOLUTE', s.outputs['Y'])), 2.6), clamp=True)
    pud = t.math('GREATER_THAN', t.math('MULTIPLY', t.noise(t.scaled(2.4), 2.0, 0.4), rad), 0.36)
    col = t.mix(pud, col, _c(base, 0.5))
    rough = t.math('ADD', t.math('MULTIPLY', pud, -0.68), 0.72, clamp=True)
    t.out(col, rough)
    return pud

def paver(m, base):
    t = NT(m)
    br = t.node('ShaderNodeTexBrick', in_Scale=5.0, in_Mortar_Size=0.025, in_Bias=0.0, offset=0.5, squash=1.0)
    br.inputs['Color1'].default_value = _c(base, 1.1); br.inputs['Color2'].default_value = _c(base, 0.85); br.inputs['Mortar'].default_value = _c(base, 0.35)
    t.link(t.co, br.inputs['Vector'])
    grime = t.ramp(t.noise(t.scaled(7), 6.0), 0.35, 0.75, _c((0.55, 0.55, 0.55)), (1.1, 1.1, 1.1, 1))
    col = t.mix(1.0, br.outputs['Color'], grime, 'MULTIPLY')
    wet = t.math('GREATER_THAN', t.noise(t.scaled(2.5), 2.0), 0.62)
    t.out(col, t.math('ADD', t.math('MULTIPLY', wet, -0.5), 0.8))

def worn_paint(m, base, ground):
    t = NT(m)
    keep = t.math('GREATER_THAN', t.noise(t.scaled(16), 4.0, 0.6), 0.42)
    t.out(t.mix(keep, _c(ground), _c(base)))
    t.b.inputs['Emission Strength'].default_value = 0.3

def water(m, base):
    t = NT(m)
    w = t.node('ShaderNodeTexWave', wave_type='RINGS', in_Scale=2.0, in_Distortion=6.0, in_Detail=3.0); t.link(t.co, w.inputs['Vector'])
    t.out(t.ramp(t.noise(t.scaled(3), 2.0), 0.3, 0.7, _c(base, 0.8), _c(base, 1.5)))
    t.bump(w.outputs['Fac'], 0.25, 0.01)

def neon_world(world, strength=0.9):
    """Glossy rays see a magenta/cyan neon skyline; camera/diffuse rays keep the dark night world."""
    nt = world.node_tree; n = nt.nodes; l = nt.links
    bg = n['Background']; out = n['World Output']
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], sep.inputs[0])
    r = n.new('ShaderNodeValToRGB'); l.new(sep.outputs['X'], r.inputs['Fac'])
    e = r.color_ramp.elements; e[0].position = 0.3; e[0].color = (0.9, 0.05, 0.8, 1); e[1].position = 0.7; e[1].color = (0.05, 0.6, 1.0, 1)
    e.new(0.5).color = (0.08, 0.06, 0.14, 1)
    hz = n.new('ShaderNodeMath'); hz.operation = 'LESS_THAN'; l.new(sep.outputs['Z'], hz.inputs[0]); hz.inputs[1].default_value = 0.62
    mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(hz.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (0.02, 0.02, 0.05, 1); l.new(r.outputs['Color'], mx.inputs[7])
    nb = n.new('ShaderNodeBackground'); l.new(mx.outputs[2], nb.inputs['Color']); nb.inputs['Strength'].default_value = strength
    lp = n.new('ShaderNodeLightPath'); ms = n.new('ShaderNodeMixShader')
    l.new(lp.outputs['Is Glossy Ray'], ms.inputs[0]); l.new(bg.outputs[0], ms.inputs[1]); l.new(nb.outputs[0], ms.inputs[2])
    l.new(ms.outputs[0], out.inputs['Surface'])
