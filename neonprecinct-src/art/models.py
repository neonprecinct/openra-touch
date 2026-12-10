# Low-poly models for Neon Precinct. Units: 1 Blender unit = 1 OpenRA cell. Facing 0 = +Y (north), turrets pivot at origin.
import math
import blib as B

def wheels(m, M, xs, ys, r=0.09, w=0.07, z=None):
    for x in xs:
        for y in ys:
            m.cyl((x, y, r if z is None else z), r, w, M['tire'], axis='x', verts=10)

def lightbar(m, M, y, z, w=0.22, parent=None):
    m.box((-w / 4, y, z), (w / 2, 0.06, 0.035), M['red'], bevel=0, parent=parent)
    m.box((w / 4, y, z), (w / 2, 0.06, 0.035), M['blue'], bevel=0, parent=parent)

# ---------------- police vehicles ----------------
def intc_body(m, M):
    m.box((0, 0, 0.12), (0.34, 0.78, 0.1), M['body'], 0.03)
    m.box((0, -0.04, 0.21), (0.3, 0.42, 0.1), M['glass'], 0.03)
    m.box((0, 0.26, 0.17), (0.32, 0.22, 0.03), M['white'] if False else M['steel'], 0.01)
    m.box((0, 0, 0.175), (0.35, 0.12, 0.012), M['team'], 0)
    m.box((0, -0.36, 0.16), (0.3, 0.05, 0.03), M['team'], 0)
    for x in (-0.12, 0.12): m.box((x, 0.39, 0.13), (0.06, 0.02, 0.025), M['white'], 0)
    for x in (-0.12, 0.12): m.box((x, -0.39, 0.13), (0.06, 0.02, 0.025), M['red'], 0)
    wheels(m, M, (-0.17, 0.17), (-0.24, 0.25), 0.07, 0.05)
def intc_turret(m, M, dz=0.0):
    m.box((0, 0, 0.29 + dz), (0.16, 0.16, 0.06), M['dark'], 0.02)
    lightbar(m, M, -0.08, 0.33 + dz, 0.2)
    m.cyl((0, 0.15, 0.3 + dz), 0.02, 0.24, M['steel'], axis='y', verts=6)

def papc_body(m, M):
    m.box((0, 0, 0.2), (0.48, 0.9, 0.26), M['body'], 0.04)
    m.box((0, 0.38, 0.27), (0.42, 0.12, 0.08), M['glass'], 0.02)
    m.box((0, -0.05, 0.34), (0.5, 0.55, 0.02), M['team'], 0)
    m.box((0, -0.1, 0.36), (0.18, 0.2, 0.05), M['dark'], 0.01)
    for s in (-1, 1): m.box((s * 0.245, -0.1, 0.22), (0.01, 0.5, 0.05), M['team'], 0)
    lightbar(m, M, 0.3, 0.355, 0.3)
    m.cyl((0.12, 0.25, 0.4), 0.018, 0.2, M['steel'], axis='y', verts=6)
    for x in (-0.14, 0.14): m.box((x, 0.455, 0.18), (0.08, 0.02, 0.03), M['white'], 0)
    wheels(m, M, (-0.25, 0.25), (-0.3, 0.0, 0.3), 0.09, 0.07)

def swat_body(m, M):
    m.box((0, 0, 0.18), (0.6, 0.98, 0.22), M['body'], 0.04)
    m.box((0, 0.45, 0.15), (0.56, 0.1, 0.16), M['steel'], 0.02, rot=(25, 0, 0))
    for s in (-1, 1): m.box((s * 0.3, 0, 0.18), (0.02, 0.8, 0.1), M['team'], 0)
    m.box((0, -0.46, 0.24), (0.4, 0.04, 0.06), M['red'], 0)
    wheels(m, M, (-0.31, 0.31), (-0.33, 0.0, 0.33), 0.11, 0.08)
def swat_turret(m, M):
    m.box((0, -0.04, 0.36), (0.38, 0.44, 0.14), M['body'], 0.03)
    m.box((0, -0.04, 0.435), (0.3, 0.3, 0.012), M['team'], 0)
    m.cyl((0, 0.36, 0.37), 0.04, 0.5, M['steel'], axis='y', verts=8)
    m.box((0, 0.2, 0.37), (0.12, 0.1, 0.1), M['dark'], 0.01)
    lightbar(m, M, -0.22, 0.45, 0.22)

def legs(m, M, n_side, span, length, z, thick=0.06, mat='steel'):
    for s in (-1, 1):
        for i in range(n_side):
            y = (i - (n_side - 1) / 2) * span
            m.box((s * (0.2 + length / 2), y, z), (length, thick, thick), M[mat], 0.01, rot=(0, -s * 25, 0))
            m.box((s * (0.22 + length), y, z / 2), (thick, thick, z), M[mat], 0.01)

def rmech_body(m, M):
    for s in (-1, 1):
        m.box((s * 0.22, 0, 0.18), (0.14, 0.22, 0.34), M['steel'], 0.02)
        m.box((s * 0.22, 0.04, 0.03), (0.2, 0.36, 0.06), M['dark'], 0.01)
        m.box((s * 0.3, 0, 0.22), (0.02, 0.14, 0.12), M['team'], 0)
    m.box((0, 0, 0.36), (0.42, 0.36, 0.12), M['body'], 0.03)
def rmech_turret(m, M):
    m.box((0, -0.02, 0.5), (0.5, 0.46, 0.2), M['body'], 0.04)
    m.box((0, 0.2, 0.52), (0.3, 0.06, 0.06), M['white'], 0)
    m.box((0, -0.02, 0.605), (0.4, 0.3, 0.012), M['team'], 0)
    for x in (-0.085, 0.085): m.cyl((x, 0.42, 0.5), 0.035, 0.5, M['steel'], axis='y', verts=8)
    lightbar(m, M, -0.15, 0.62, 0.26)

def ptruck_body(m, M):
    m.box((0, 0.32, 0.2), (0.5, 0.3, 0.3), M['body'], 0.04)
    m.box((0, 0.46, 0.26), (0.44, 0.03, 0.1), M['glass'], 0)
    m.box((0, -0.15, 0.24), (0.54, 0.7, 0.36), M['steel'], 0.03)
    m.box((0, -0.15, 0.425), (0.4, 0.5, 0.012), M['team'], 0)
    for y in (-0.38, -0.15, 0.08): m.box((0.275, y, 0.26), (0.01, 0.12, 0.12), M['cyan'], 0)
    m.cyl((0, -0.2, 0.47), 0.12, 0.06, M['dark'], verts=12)
    m.cyl((0, -0.2, 0.52), 0.08, 0.04, M['screen'], verts=12)
    lightbar(m, M, 0.32, 0.37, 0.26)
    wheels(m, M, (-0.27, 0.27), (-0.38, -0.08, 0.32), 0.1, 0.08)

def pmcv_body(m, M):
    m.box((0, 0.45, 0.24), (0.6, 0.36, 0.36), M['body'], 0.04)
    m.box((0, 0.63, 0.32), (0.52, 0.03, 0.14), M['glass'], 0)
    m.box((0, -0.18, 0.3), (0.66, 0.92, 0.46), M['steel'], 0.04)
    m.box((0, -0.18, 0.535), (0.5, 0.7, 0.012), M['team'], 0)
    m.box((0, -0.18, 0.56), (0.2, 0.2, 0.06), M['dark'], 0.01)
    m.cyl((0.2, -0.45, 0.62), 0.012, 0.3, M['steel'], verts=6)
    m.sphere((0.2, -0.45, 0.78), 0.025, M['red'], seg=8)
    for s in (-1, 1): m.box((s * 0.335, -0.18, 0.32), (0.01, 0.8, 0.04), M['blue'], 0)
    lightbar(m, M, 0.42, 0.44, 0.34)
    wheels(m, M, (-0.33, 0.33), (-0.5, -0.2, 0.1, 0.45), 0.12, 0.09)

# ---------------- hacker vehicles ----------------
def bike_body(m, M):
    m.cyl((0, 0.26, 0.09), 0.09, 0.05, M['tire'], axis='x', verts=10)
    m.cyl((0, -0.24, 0.09), 0.1, 0.07, M['tire'], axis='x', verts=10)
    m.box((0, 0.0, 0.16), (0.12, 0.42, 0.08), M['body'], 0.02)
    m.box((0, 0.12, 0.2), (0.14, 0.14, 0.06), M['team'], 0.02)
    m.box((0, -0.1, 0.22), (0.09, 0.14, 0.03), M['dark'], 0.01)
    m.box((0, 0.0, 0.04), (0.16, 0.44, 0.012), M['magenta'], 0)
    m.box((0, 0.32, 0.17), (0.05, 0.02, 0.03), M['cyan'], 0)
    # rider
    m.box((0, -0.05, 0.32), (0.1, 0.1, 0.16), M['cloth'], 0.02, rot=(-25, 0, 0))
    m.sphere((0, 0.01, 0.44), 0.05, M['dark'], seg=8)
    m.box((0, 0.045, 0.445), (0.07, 0.02, 0.02), M['cyan'], 0)
    m.cyl((0.07, 0.12, 0.25), 0.012, 0.16, M['steel'], axis='y', verts=6)

def hcar_body(m, M):
    m.box((0, 0, 0.1), (0.38, 0.8, 0.09), M['body'], 0.03)
    m.box((0, -0.08, 0.18), (0.32, 0.34, 0.08), M['glass'], 0.03)
    m.box((0, 0.24, 0.155), (0.34, 0.24, 0.02), M['team'], 0.01)
    m.box((0, -0.36, 0.17), (0.38, 0.06, 0.012), M['dark'], 0)
    m.box((0, 0, 0.035), (0.42, 0.84, 0.01), M['magenta'], 0)
    for x in (-0.13, 0.13): m.box((x, 0.4, 0.11), (0.06, 0.02, 0.02), M['cyan'], 0)
    wheels(m, M, (-0.2, 0.2), (-0.25, 0.25), 0.075, 0.07)
def hcar_turret(m, M):
    m.box((0, -0.04, 0.27), (0.18, 0.2, 0.08), M['dark'], 0.02)
    for x in (-0.05, 0.05):
        m.box((x, 0.1, 0.28), (0.06, 0.26, 0.06), M['steel'], 0.01)
        m.box((x, 0.235, 0.28), (0.045, 0.01, 0.045), M['magenta'], 0)
    m.box((0, -0.04, 0.315), (0.14, 0.12, 0.012), M['team'], 0)

def spider_body(m, M):
    m.sphere((0, 0, 0.32), 0.3, M['body'], seg=10, scale=(1, 1.15, 0.55))
    m.box((0, 0, 0.41), (0.38, 0.4, 0.012), M['team'], 0)
    for s in (-1, 1):
        for i, y in enumerate((-0.24, 0.0, 0.24)):
            ang = (i - 1) * 25
            dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            x1, y1 = s * (0.22 + 0.2 * dx), y + 0.2 * dy * s
            m.box((s * 0.24 + s * 0.08 * dx, y + 0.08 * dy * s, 0.4), (0.22, 0.05, 0.05), M['steel'], 0.01, rot=(0, -s * 30, s * ang))
            m.box((x1 + s * 0.08, y1, 0.2), (0.05, 0.05, 0.42), M['dark'], 0.01, rot=(0, s * 15, 0))
            m.sphere((x1 + s * 0.04, y1, 0.43), 0.035, M['magenta'], seg=6)
def spider_turret(m, M):
    m.box((0, -0.02, 0.56), (0.36, 0.36, 0.14), M['dark'], 0.04)
    for x in (-0.085, 0.085): m.cyl((x, 0.36, 0.56), 0.035, 0.46, M['steel'], axis='y', verts=8)
    m.box((0, 0.16, 0.6), (0.22, 0.04, 0.04), M['cyan'], 0)
    m.box((0, -0.06, 0.635), (0.26, 0.2, 0.012), M['team'], 0)

def hvan_body(m, M):
    m.box((0, 0, 0.24), (0.5, 0.9, 0.36), M['body'], 0.05)
    m.box((0, 0.42, 0.3), (0.46, 0.04, 0.12), M['glass'], 0)
    m.box((0, -0.08, 0.425), (0.44, 0.6, 0.012), M['team'], 0)
    for s in (-1, 1):
        m.box((s * 0.255, -0.1, 0.26), (0.01, 0.6, 0.03), M['magenta'], 0)
        m.box((s * 0.255, -0.1, 0.2), (0.01, 0.4, 0.02), M['cyan'], 0)
    m.cyl((0.12, -0.25, 0.55), 0.01, 0.26, M['steel'], verts=6)
    m.cyl((-0.1, -0.15, 0.5), 0.1, 0.03, M['dark'], verts=12, rot=(30, 0, 0))
    m.sphere((0.12, -0.25, 0.69), 0.02, M['magenta'], seg=6)
    wheels(m, M, (-0.26, 0.26), (-0.3, 0.28), 0.1, 0.07)

def hmcv_body(m, M):
    m.box((0, 0, 0.28), (0.66, 1.3, 0.44), M['body'], 0.05)
    for s in (-1, 1):
        for i in range(5): m.box((s * 0.335, -0.45 + i * 0.22, 0.34), (0.01, 0.16, 0.12), M['glass'], 0)
        m.box((s * 0.335, 0, 0.22), (0.01, 1.2, 0.03), M['magenta'], 0)
    m.box((0, 0.65, 0.34), (0.6, 0.02, 0.18), M['glass'], 0)
    m.box((0, 0, 0.505), (0.56, 1.1, 0.012), M['team'], 0)
    for y in (-0.35, 0.05): m.box((0, y, 0.55), (0.3, 0.26, 0.08), M['dark'], 0.01)
    m.cyl((0.2, 0.35, 0.62), 0.12, 0.03, M['dark'], verts=12, rot=(35, 0, 0))
    for x in (-0.18, 0.18): m.box((x, 0.66, 0.2), (0.08, 0.02, 0.03), M['cyan'], 0)
    wheels(m, M, (-0.34, 0.34), (-0.45, 0.45), 0.12, 0.09)

# ---------------- aircraft (rendered at flight height, shadow below) ----------------
def pdrone_body(m, M):
    z = 0.0
    m.box((0, 0, z), (0.28, 0.4, 0.1), M['body'], 0.04)
    m.box((0, 0.0, z + 0.055), (0.2, 0.26, 0.012), M['team'], 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((sx * 0.18, sy * 0.2, z + 0.02), (0.2, 0.03, 0.03), M['steel'], 0, rot=(0, 0, sx * sy * 45))
            m.cyl((sx * 0.27, sy * 0.29, z + 0.05), 0.12, 0.01, M['dark'], verts=16)
            m.cyl((sx * 0.27, sy * 0.29, z + 0.06), 0.13, 0.005, M['blue'] if sy > 0 else M['red'], verts=16)
    m.box((0, 0.21, z - 0.02), (0.08, 0.04, 0.04), M['white'], 0)
    for x in (-0.2, 0.2): m.cyl((x, 0.05, z - 0.07), 0.025, 0.25, M['steel'], axis='y', verts=6)
def gdrone_body(m, M):
    z = 0.0
    m.box((0, 0, z), (0.3, 0.7, 0.14), M['body'], 0.05)
    m.box((0, 0.22, z + 0.02), (0.2, 0.2, 0.1), M['glass'], 0.03)
    m.box((0, -0.1, z + 0.075), (0.22, 0.3, 0.012), M['team'], 0)
    for s in (-1, 1):
        m.box((s * 0.3, -0.05, z + 0.01), (0.34, 0.12, 0.03), M['steel'], 0.01)
        m.cyl((s * 0.48, -0.05, z + 0.05), 0.2, 0.01, M['dark'], verts=18)
        m.cyl((s * 0.48, -0.05, z + 0.06), 0.21, 0.005, M['magenta'], verts=18)
        m.cyl((s * 0.16, 0.1, z - 0.07), 0.03, 0.3, M['steel'], axis='y', verts=6)
    m.box((0, -0.4, z + 0.05), (0.06, 0.2, 0.12), M['dark'], 0.01)
    m.box((0, -0.5, z + 0.1), (0.04, 0.02, 0.06), M['cyan'], 0)

# ---------------- infantry ----------------
INF_STYLE = {
 'riot': dict(body='body', accent='blue', helmet=True, weapon='rifle', shield=True),
 'peng': dict(body='cloth', accent='amber', helmet=True, weapon='tool', pack=True),
 'hkr': dict(body='cloth', accent='magenta', hood=True, weapon='smg'),
 'cyb': dict(body='steel', accent='cyan', weapon='rocket', cyborg=True),
 'heng': dict(body='cloth', accent='cyan', hood=True, weapon='laptop'),
}
def infantry(m, M, kind, pose, t):
    """pose: stand, run, shoot, die1, die2, crushed. t = phase (0..1)."""
    st = INF_STYLE[kind]
    root = m.empty((0, 0, 0))
    lean = 0; fall = 0; sink = 0
    if pose == 'run': lean = 12
    if pose == 'die1': fall = 90 * min(1, t * 1.4)
    if pose == 'die2': sink = t
    if pose == 'crushed': fall = 90
    root.rotation_euler = (math.radians(-fall), 0, 0)
    body = m.empty((0, 0, 0), parent=root)
    body.rotation_euler = (math.radians(-lean), 0, 0)
    sc = 1.0 - 0.7 * sink
    body.scale = (1, 1, sc)
    sw = math.sin(t * 2 * math.pi) * (35 if pose == 'run' else 0)
    for s, ph in ((-1, 1), (1, -1)):
        leg = m.empty((s * 0.045, 0, 0.2), parent=body)
        leg.rotation_euler = (math.radians(sw * ph), 0, 0)
        m.box((0, 0, -0.1), (0.055, 0.06, 0.2), M['dark'], 0.01, parent=leg)
        m.box((0, 0.02, -0.195), (0.06, 0.09, 0.03), M['tire'], 0, parent=leg)
    m.box((0, 0, 0.29), (0.15, 0.09, 0.19), M[st['body']], 0.02, parent=body)
    m.box((0, 0.047, 0.3), (0.11, 0.008, 0.1), M['team'], 0, parent=body)
    m.box((0, -0.047, 0.32), (0.06, 0.008, 0.04), M[st['accent']], 0, parent=body)
    if st.get('pack'): m.box((0, -0.07, 0.3), (0.12, 0.06, 0.14), M['steel'], 0.01, parent=body)
    if st.get('cyborg'):
        m.box((0.1, 0, 0.36), (0.06, 0.06, 0.06), M['steel'], 0.01, parent=body)
        m.box((0, 0.05, 0.42), (0.06, 0.02, 0.02), M['cyan'], 0, parent=body)
    m.sphere((0, 0, 0.43), 0.055, M['skin'] if not st.get('cyborg') else M['steel'], seg=8, parent=body)
    if st.get('helmet'):
        m.sphere((0, -0.005, 0.45), 0.062, M['dark'], seg=8, scale=(1, 1, 0.8), parent=body)
        m.box((0, 0.05, 0.43), (0.08, 0.012, 0.025), M['glass'], 0, parent=body)
    if st.get('hood'):
        m.sphere((0, -0.01, 0.445), 0.065, M['cloth'], seg=8, parent=body)
        m.box((0, 0.052, 0.43), (0.06, 0.008, 0.015), M[st['accent']], 0, parent=body)
    aim = pose == 'shoot'
    arm = m.empty((0, 0.0, 0.36), parent=body)
    arm.rotation_euler = (math.radians(80 if aim else (sw * -0.6 + 10)), 0, 0)
    for s in (-1, 1): m.box((s * 0.09, 0, -0.07), (0.04, 0.04, 0.15), M[st['body']], 0.005, parent=arm)
    w = st['weapon']
    if w in ('rifle', 'smg'):
        m.box((0.04, 0.0, -0.15), (0.025, 0.035, 0.18 if w == 'rifle' else 0.12), M['steel'], 0, parent=arm)
        if aim and t < 0.5: m.sphere((0.04, 0, -0.27), 0.03, M['amber'], seg=6, parent=arm)
    elif w == 'rocket':
        m.cyl((0.1, 0.0, -0.12), 0.03, 0.24, M['steel'], verts=8, parent=arm)
        m.box((0.1, 0.0, -0.245), (0.04, 0.04, 0.01), M['cyan'], 0, parent=arm)
        if aim and t < 0.5: m.sphere((0.1, 0, -0.27), 0.035, M['amber'], seg=6, parent=arm)
    elif w == 'tool':
        m.box((0.09, 0.0, -0.16), (0.07, 0.03, 0.05), M['amber'], 0, parent=arm)
    elif w == 'laptop':
        m.box((0, 0.0, -0.15), (0.12, 0.08, 0.01), M['dark'], 0, parent=arm)
        m.box((0, -0.03, -0.12), (0.12, 0.01, 0.07), M['screen'], 0, parent=arm)
    if st.get('shield'):
        m.box((-0.11, 0.05, 0.27), (0.02, 0.1 if True else 0, 0.26), M['glass'], 0, parent=body)
        m.box((-0.12, 0.05, 0.39), (0.01, 0.1, 0.012), M['blue'], 0, parent=body)
    if pose == 'crushed':
        root.scale = (1.2, 1.2, 0.25)
    m.root.location = (0, 0, 0)
    return root

# ---------------- buildings ----------------
def slab(m, M, w, h, z=0.05, mat='concrete'):
    m.box((0, 0, z / 2), (w - 0.06, h - 0.06, z), M[mat], 0.01)
def windows(m, M, x0, x1, y, z0, z1, mat, nx=4, nz=3, face='S'):
    for i in range(nx):
        for k in range(nz):
            x = x0 + (i + 0.5) * (x1 - x0) / nx; z = z0 + (k + 0.5) * (z1 - z0) / nz
            if face == 'S': m.box((x, y, z), ((x1 - x0) / nx * 0.6, 0.01, (z1 - z0) / nz * 0.5), M[mat], 0)
            else: m.box((y, x, z), (0.01, (x1 - x0) / nx * 0.6, (z1 - z0) / nz * 0.5), M[mat], 0)
def block(m, M, c, s, mat='body', win=None, roofteam=True, nx=3, nz=2):
    x, y, z0 = c; sx, sy, sz = s
    m.box((x, y, z0 + sz / 2), (sx, sy, sz), M[mat], 0.02)
    if roofteam:
        zz = z0 + sz + 0.006
        m.box((x, y - sy * 0.42, zz), (sx * 0.86, 0.05, 0.012), M['team'], 0); m.box((x, y + sy * 0.42, zz), (sx * 0.86, 0.05, 0.012), M['team'], 0)
        m.box((x - sx * 0.42, y, zz), (0.05, sy * 0.86, 0.012), M['team'], 0); m.box((x + sx * 0.42, y, zz), (0.05, sy * 0.86, 0.012), M['team'], 0)
        m.box((x, y, zz - 0.003), (sx * 0.5, sy * 0.5, 0.008), M['roof'], 0)
    if win:
        windows(m, M, x - sx / 2 + 0.03, x + sx / 2 - 0.03, y - sy / 2 - 0.004, z0 + 0.05, z0 + sz - 0.05, win, nx, nz, 'S')
        windows(m, M, y - sy / 2 + 0.03, y + sy / 2 - 0.03, x + sx / 2 + 0.004, z0 + 0.05, z0 + sz - 0.05, win, nx, nz, 'E')
def sign(m, M, c, s, mat):
    m.box(c, s, M[mat], 0)

def hdrop(m, M, x, y, h, mat):
    m.box((x, y, h / 2), (0.05, 0.05, h), M['steel'], 0)
    m.sphere((x, y, h), 0.03, M[mat], seg=6)

def building(m, M, bid, w, h, fac):
    acc = 'blue' if fac == 'police' else 'magenta'
    acc2 = 'white' if fac == 'police' else 'cyan'
    win = 'screen' if fac == 'police' else 'cyan'
    slab(m, M, w, h, mat='concrete')
    if bid in ('phq', 'hhq'):
        block(m, M, (0, 0.25, 0.05), (2.4, 2.0, 0.7), win=win, nx=6, nz=2)
        block(m, M, (0.4, 0.3, 0.75), (1.1, 1.0, 1.4 if fac == 'police' else 1.2), mat='steel', win=win, nx=3, nz=5)
        m.box((-0.75, -0.95, 0.12), (0.7, 0.5, 0.14), M['dark'], 0.01)
        sign(m, M, (-0.75, -1.205, 0.3), (0.6, 0.01, 0.12), acc)
        if fac == 'police':
            lightbar(m, M, 0.3, 2.2, 0.5)
            m.box((-0.75, -0.6, 0.85), (0.5, 0.5, 0.012), M['team'], 0)
            m.box((-0.75, -0.6, 0.86), (0.36, 0.06, 0.004), M['white'], 0); m.box((-0.75, -0.6, 0.86), (0.06, 0.36, 0.004), M['white'], 0)
        else:
            for i in range(3): hdrop(m, M, 0.2 + i * 0.25, 0.6, 2.2 + i * 0.15, 'magenta')
            m.cyl((-0.6, 0.6, 0.9), 0.3, 0.06, M['dark'], verts=14, rot=(35, 0, 30))
    elif bid in ('psub', 'hgen'):
        for i, (x, y) in enumerate(((-0.45, 0.35), (0.45, 0.35), (-0.45, -0.35))):
            m.box((x, y, 0.25), (0.5, 0.4, 0.4), M['steel'], 0.02)
            for k in range(4): m.box((x - 0.18 + k * 0.12, y - 0.205, 0.25), (0.06, 0.01, 0.3), M['dark'], 0)
            m.cyl((x, y, 0.52), 0.06, 0.14, M['dark'], verts=8)
            m.sphere((x, y, 0.62), 0.05, M[acc2], seg=8)
        m.box((0.45, -0.35, 0.12), (0.5, 0.5, 0.14), M['steel'], 0.01)
        m.box((0.45, -0.35, 0.195), (0.5, 0.08, 0.012), M['team'], 0)
        m.cyl((0.45, -0.35, 0.3), 0.12, 0.22, M[acc], verts=10)
        for x in (-0.45, 0.45): m.box((x * 0.0, 0.35, 0.7), (1.0, 0.02, 0.02), M['steel'], 0)
    elif bid in ('pdepot', 'hden'):
        block(m, M, (0, 0.55, 0.05), (2.6, 1.0, 0.6), win=win, nx=6, nz=1)
        m.box((-0.55, -0.55, 0.08), (1.1, 1.3, 0.06), M['dark'], 0.01)
        for y in (-0.15, -0.55, -0.95): m.box((-0.55, y, 0.115), (1.0, 0.03, 0.004), M[acc2], 0)
        m.cyl((0.75, -0.4, 0.4), 0.38, 0.7, M['steel'], verts=14)
        m.cyl((0.75, -0.4, 0.76), 0.3, 0.02, M['team'], verts=14)
        for k in range(3): m.cyl((0.75, -0.4, 0.2 + k * 0.2), 0.385, 0.02, M[acc], verts=14)
    elif bid in ('pbar', 'hsafe'):
        block(m, M, (0, 0.15, 0.05), (1.7, 1.3, 0.5), win=win, nx=4, nz=2)
        m.box((0, -0.62, 0.15), (0.5, 0.2, 0.2), M['dark'], 0.01)
        sign(m, M, (0, -0.725, 0.36), (0.5, 0.01, 0.06), acc)
        if fac == 'police': m.box((0.5, 0.2, 0.64), (0.08, 0.08, 0.2), M['steel'], 0); m.sphere((0.5, 0.2, 0.78), 0.04, M['red'], seg=6)
        else: m.cyl((0.4, 0.3, 0.6), 0.18, 0.03, M['dark'], verts=12, rot=(35, 0, 0))
    elif bid in ('pmotor', 'hchop'):
        block(m, M, (0, 0.35, 0.05), (2.7, 2.0, 0.55), win=None)
        for x in (-0.8, 0, 0.8):
            m.box((x, -0.66, 0.28), (0.6, 0.02, 0.42), M['dark'], 0)
            m.box((x, -0.67, 0.52), (0.6, 0.01, 0.03), M[acc2], 0)
        m.box((0, -1.1, 0.06), (2.6, 0.7, 0.03), M['dark'], 0)
        for x in (-0.8, 0, 0.8): m.box((x, -1.1, 0.08), (0.04, 0.5, 0.004), M['amber'], 0)
        sign(m, M, (0.9, -0.67, 0.75), (0.7, 0.01, 0.14), acc)
    elif bid in ('phpad', 'hnest'):
        m.box((0, 0, 0.12), (1.7, 1.7, 0.16), M['steel'], 0.02)
        m.cyl((0, 0, 0.205), 0.75, 0.01, M['team'], verts=20)
        m.cyl((0, 0, 0.21), 0.6, 0.012, M['dark'], verts=20)
        if fac == 'police':
            m.box((-0.18, 0, 0.22), (0.08, 0.6, 0.006), M['white'], 0); m.box((0.18, 0, 0.22), (0.08, 0.6, 0.006), M['white'], 0); m.box((0, 0, 0.22), (0.36, 0.08, 0.006), M['white'], 0)
        else:
            for k in range(6):
                a = k * math.pi / 3; m.box((0.4 * math.cos(a), 0.4 * math.sin(a), 0.22), (0.08, 0.08, 0.006), M['cyan'], 0)
        for x in (-0.82, 0.82):
            for y in (-0.82, 0.82): m.sphere((x, y, 0.22), 0.03, M[acc], seg=6)
    elif bid in ('ptower', 'hsig'):
        block(m, M, (0, 0.1, 0.05), (1.4, 1.3, 0.45), win=win, nx=3, nz=1)
        m.box((0.2, 0.2, 1.0), (0.12, 0.12, 1.1), M['steel'], 0)
        if fac == 'police':
            m.cyl((0.2, 0.2, 1.6), 0.35, 0.05, M['dark'], verts=16, rot=(55, 0, 20))
            m.cyl((0.2, 0.2, 1.62), 0.25, 0.02, M['team'], verts=16, rot=(55, 0, 20))
            m.sphere((0.2, 0.2, 1.62), 0.05, M['blue'], seg=8)
        else:
            for k in range(4): m.cyl((0.2, 0.2, 1.1 + k * 0.18), 0.22 - k * 0.04, 0.02, M['magenta'], verts=12)
            m.sphere((0.2, 0.2, 1.8), 0.05, M['cyan'], seg=8)
        m.box((-0.45, -0.35, 0.6), (0.3, 0.3, 0.08), M['team'], 0)
    elif bid in ('plab', 'hfarm'):
        if fac == 'police':
            block(m, M, (0, 0.1, 0.05), (1.6, 1.4, 0.4), win=win, nx=4, nz=1)
            m.sphere((0.1, 0.1, 0.45), 0.5, M['glass'], seg=16, scale=(1, 1, 0.6))
            m.cyl((0.1, 0.1, 0.46), 0.52, 0.02, M['team'], verts=16)
            m.cyl((0.1, 0.1, 0.62), 0.12, 0.25, M['blue'], verts=10)
        else:
            for i in range(4):
                x = -1.05 + i * 0.7
                m.box((x, 0.1, 0.4), (0.5, 1.4, 0.7), M['dark'], 0.02)
                for k in range(5): m.box((x, -0.605, 0.12 + k * 0.12), (0.4, 0.01, 0.03), M['cyan'] if (i + k) % 2 else M['magenta'], 0)
                m.box((x, 0.1, 0.756), (0.4, 1.2, 0.012), M['team'], 0)
    elif bid in ('puplink', 'hnode'):
        m.box((0, 0, 0.15), (1.8, 0.8, 0.2), M['steel'], 0.02)
        m.box((0, 0, 0.26), (1.6, 0.6, 0.012), M['team'], 0)
        if fac == 'police':
            m.box((0.4, 0.05, 0.6), (0.12, 0.12, 0.7), M['steel'], 0)
            m.cyl((0.4, 0.05, 1.05), 0.42, 0.06, M['body'], verts=18, rot=(60, 0, -20))
            m.cyl((0.4, 0.05, 1.07), 0.3, 0.02, M['white'], verts=18, rot=(60, 0, -20))
            m.box((-0.5, 0, 0.4), (0.5, 0.4, 0.3), M['body'], 0.02)
            sign(m, M, (-0.5, -0.205, 0.45), (0.4, 0.01, 0.08), 'blue')
        else:
            for k, x in enumerate((-0.55, 0.0, 0.55)):
                m.box((x, 0, 0.55), (0.22, 0.22, 0.6 + k * 0.1), M['dark'], 0.01)
                for j in range(4): m.box((x, -0.115, 0.32 + j * 0.13), (0.16, 0.01, 0.03), M['magenta'], 0)
            m.sphere((0.0, 0.0, 1.1), 0.16, M['cyan'], seg=10)
            for x in (-0.55, 0.55): m.box((x / 2, 0, 1.0), (0.55, 0.02, 0.02), M['magenta'], 0, rot=(0, 25 if x < 0 else -25, 0))
    elif bid in ('pturret', 'hturret', 'paa', 'hsam'):
        m.cyl((0, 0, 0.14), 0.4 if w == 1 else 0.45, 0.24, M['steel'], verts=12)
        m.cyl((0, 0, 0.265), 0.34, 0.012, M['team'], verts=12)
        m.cyl((0, 0, 0.268), 0.27, 0.014, M['roof'], verts=12)
        if bid == 'hsam':
            m.box((0.5, 0, 0.12), (0.7, 0.6, 0.2), M['dark'], 0.01)
            m.box((0.5, -0.305, 0.12), (0.5, 0.01, 0.04), M['magenta'], 0)
    return m

def def_turret(m, M, bid):
    z = 0.28
    if bid in ('pturret', 'hturret'):
        acc = 'blue' if bid == 'pturret' else 'magenta'
        m.box((0, -0.03, z + 0.09), (0.36, 0.38, 0.16), M['body'], 0.03)
        m.box((0, -0.03, z + 0.175), (0.26, 0.26, 0.01), M['team'], 0)
        m.cyl((0, 0.36, z + 0.1), 0.04, 0.46, M['steel'], axis='y', verts=8)
        m.box((0, 0.16, z + 0.14), (0.2, 0.04, 0.03), M[acc], 0)
    elif bid == 'paa':
        m.box((0, 0, z + 0.1), (0.36, 0.34, 0.18), M['body'], 0.03)
        m.box((0, 0, z + 0.195), (0.24, 0.22, 0.01), M['team'], 0)
        for x in (-0.13, 0.13): m.cyl((x, 0.28, z + 0.3), 0.025, 0.4, M['steel'], axis='y', verts=6, rot=(90 - 30, 0, 0))
        m.box((0, 0.17, z + 0.2), (0.16, 0.03, 0.03), M['blue'], 0)
    elif bid == 'hsam':
        m.box((0, 0, z + 0.06), (0.4, 0.4, 0.1), M['dark'], 0.02)
        for x in (-0.1, 0.1):
            m.box((x, 0.05, z + 0.25), (0.16, 0.5, 0.16), M['body'], 0.02, rot=(30, 0, 0))
            m.box((x, 0.31, z + 0.39), (0.12, 0.01, 0.12), M['magenta'], 0, rot=(30, 0, 0))
        m.box((0, -0.2, z + 0.2), (0.3, 0.02, 0.2), M['team'], 0)

VEH = {'intc': (intc_body, intc_turret), 'papc': (papc_body, None), 'swat': (swat_body, swat_turret), 'rmech': (rmech_body, rmech_turret),
       'ptruck': (ptruck_body, None), 'pmcv': (pmcv_body, None), 'bike': (bike_body, None), 'hcar': (hcar_body, hcar_turret),
       'spider': (spider_body, spider_turret), 'hvan': (hvan_body, None), 'hmcv': (hmcv_body, None)}
AIR = {'pdrone': pdrone_body, 'gdrone': gdrone_body}


# ---------------- neutral skyline (TS-style tall city blocks) ----------------
def skyscraper(m, M, w, h, height, seed):
    import random
    r = random.Random(seed)
    slab(m, M, w, h, mat='concrete')
    palettes = [('magenta', 'cyan'), ('cyan', 'amber'), ('amber', 'magenta'), ('blue', 'white'), ('magenta', 'amber')]
    a1, a2 = palettes[seed % len(palettes)]
    wins = ['screen', 'cyan', 'amber', 'white']
    win = wins[r.randrange(len(wins))]
    bodym = r.choice(['body', 'steel', 'roof'])
    # podium
    pod = min(0.5, height * 0.25)
    m.box((0, 0, 0.05 + pod / 2), (w - 0.12, h - 0.12, pod), M['dark'], 0.01)
    m.box((0, -(h - 0.12) / 2 - 0.004, 0.05 + pod * 0.55), (w - 0.3, 0.01, pod * 0.4), M[a1], 0)
    # tower(s)
    tw, th = max(0.6, w - 0.35 - r.random() * 0.3), max(0.6, h - 0.35 - r.random() * 0.3)
    z0 = 0.05 + pod; tz = height - pod - 0.05
    tiers = 1 if tz < 2 else r.choice((1, 2, 2, 3))
    z = z0
    for t in range(tiers):
        seg = tz * (0.55 if tiers > 1 and t == 0 else (1.0 / tiers if t else 1.0))
        if t == tiers - 1: seg = height - z
        sx, sy = tw * (1 - 0.18 * t), th * (1 - 0.18 * t)
        m.box((0, 0, z + seg / 2), (sx, sy, seg), M[bodym], 0.015)
        floors = max(1, int(seg / 0.16))
        cols_x = max(2, int(sx / 0.14)); cols_y = max(2, int(sy / 0.14))
        # 0.2.1: varied window grids - per-building occupancy, dark floors, mixed warm/cool/dim panes, ribbon or punched windows
        occ = r.uniform(0.3, 0.7); ribbon = r.random() < 0.3
        wf = r.uniform(0.45, 0.7) if not ribbon else 0.92
        dark_floor = [r.random() < 0.15 for _ in range(floors)]
        k = 0
        for f in range(floors):
            zz = z + (f + 0.5) * seg / floors
            for (n, horiz) in ((cols_x, True), (cols_y, False)):
                for i in range(n):
                    if not dark_floor[f] and r.random() < occ:
                        wm = M[win] if r.random() < 0.7 else M[r.choice(('warm', 'dimwin', 'warm'))]
                        if horiz: m.box((-sx / 2 + (i + 0.5) * sx / n, -sy / 2 - 0.004, zz), (sx / n * wf, 0.01, seg / floors * 0.45), wm, 0)
                        else: m.box((sx / 2 + 0.004, -sy / 2 + (i + 0.5) * sy / n, zz), (0.01, sy / n * wf, seg / floors * 0.45), wm, 0)
                    k += 1
        # neon edge strip
        m.box((sx / 2 + 0.006, -sy / 2 - 0.006, z + seg / 2), (0.018, 0.018, seg), M[a1], 0)
        z += seg
    # roof clutter (0.2.1: plant room, AC units, water tank, dish)
    m.box((0, 0, z + 0.04), (tw * 0.5, th * 0.5, 0.08), M['dark'], 0.01)
    for _ in range(r.randint(1, 3)):
        ax, ay = r.uniform(-tw * 0.35, tw * 0.35), r.uniform(-th * 0.35, th * 0.35)
        m.box((ax, ay, z + 0.03), (0.09, 0.07, 0.06), M['steel'], 0.005)
        m.cyl((ax, ay, z + 0.062), 0.025, 0.004, M['dark'], verts=8)
    if r.random() < 0.5:
        tx, ty = -tw * 0.28, th * 0.22
        for lx in (-0.04, 0.04):
            for ly in (-0.04, 0.04): m.box((tx + lx, ty + ly, z + 0.06), (0.012, 0.012, 0.12), M['steel'], 0)
        m.cyl((tx, ty, z + 0.17), 0.07, 0.11, M['roof'], verts=10)
    if r.random() < 0.35:
        m.cyl((tw * 0.3, -th * 0.25, z + 0.06), 0.05, 0.01, M['steel'], verts=10, rot=(55, 0, 30))
    if r.random() < 0.6:
        m.cyl((tw * 0.2, th * 0.1, z + 0.3), 0.012, 0.5, M['steel'], verts=6)
        m.sphere((tw * 0.2, th * 0.1, z + 0.56), 0.03, M['red'], seg=6)
    # vertical neon sign on the visible SW face
    if height > 1.5:
        sh = min(1.2, height * 0.35)
        m.box((-tw * 0.25, -th / 2 - 0.05, z0 + 0.2 + sh / 2), (0.1, 0.08, sh), M['dark'], 0)
        m.box((-tw * 0.25, -th / 2 - 0.092, z0 + 0.2 + sh / 2), (0.07, 0.006, sh * 0.92), M[a2], 0)
    # extra shop/hotel signage on the podium and facade (0.2.1)
    for _ in range(r.randint(1, 2 if height > 2 else 1)):
        sc = r.choice((a1, a2, 'red', 'amber', 'cyan'))
        sxp = r.uniform(-w * 0.3, w * 0.3); szp = r.uniform(0.15, min(height * 0.6, 1.4))
        m.box((sxp, -(h - 0.12) / 2 - 0.02, 0.05 + szp), (r.uniform(0.12, 0.3), 0.012, r.uniform(0.04, 0.08)), M[sc], 0)
    # billboard on the SE face
    if w >= 2 and r.random() < 0.7:
        m.box((tw / 2 + 0.03, 0, z0 + 0.5), (0.02, th * 0.6, 0.35), M[a2 if a2 != 'white' else 'magenta'], 0)
