# Sprite manifest shared by the Blender renderer, the effects painter and the sequence generator.
# All sheets are RGBA PNGs with FrameSize metadata. Team-colour areas are rendered in pure green (hue 0.33)
# and recoloured in-engine by PlayerColorShift.

INF_FRAMES = dict(stand=(0, 1, 8), run=(8, 4, 8), shoot=(40, 2, 8), die1=(56, 6, 1), die2=(62, 6, 1), crushed=(68, 1, 1))
INF_TOTAL = 69
MAKE_FRAMES = 12

# TS-style isometric grid: a cell is a 48x24 diamond; 1 Blender unit = 1 cell side = 1024 world units.
# True 2:1 dimetric camera (30 deg elevation): 33.94 px per unit across, 29.4 px per unit of height.
ISO = True
HEIGHT_PX = 29.39
# vehicles: id -> (frame size, has_turret)
# 0.3.0: units 1.4x bigger (UNIT_SCALE applied to the models, frames grown to match)
UNIT_SCALE = 1.4
_u = lambda px: int(round(px * UNIT_SCALE / 4.0)) * 4
VEHICLES = {k: (_u(v), t) for k, (v, t) in {
 'intc': (56, True), 'papc': (64, False), 'swat': (68, True), 'rmech': (76, True), 'ptruck': (76, False), 'pmcv': (88, False),
 'bike': (56, False), 'hcar': (60, True), 'spider': (88, True), 'hvan': (76, False), 'hmcv': (96, False),
}.items()}
TURRET_SIZE = {k: _u(v) for k, v in {'intc': 44, 'swat': 56, 'rmech': 64, 'hcar': 48, 'spider': 64}.items()}
AIRCRAFT = {k: _u(v) for k, v in {'pdrone': 76, 'gdrone': 84}.items()}
INFANTRY = ['riot', 'peng', 'hkr', 'cyb', 'heng']
INF_SIZE = 56
# buildings: id -> (cells w, cells h, model height in cells after z-scale, z-scale applied to the model)
BUILDINGS = {
 'phq': (3, 3, 4.6, 1.9), 'psub': (2, 2, 1.3, 1.4), 'pdepot': (3, 3, 1.8, 1.4), 'pbar': (2, 2, 1.6, 1.5), 'pmotor': (3, 3, 1.4, 1.5), 'phpad': (2, 2, 0.5, 1.0),
 'ptower': (2, 2, 3.2, 1.5), 'plab': (2, 2, 1.5, 1.4), 'puplink': (2, 1, 2.0, 1.5), 'pturret': (1, 1, 1.0, 1.0), 'paa': (1, 1, 1.0, 1.0),
 'hhq': (3, 3, 4.8, 1.9), 'hgen': (2, 2, 1.3, 1.4), 'hden': (3, 3, 1.8, 1.4), 'hsafe': (2, 2, 1.6, 1.5), 'hchop': (3, 3, 1.4, 1.5), 'hnest': (2, 2, 0.5, 1.0),
 'hsig': (2, 2, 3.3, 1.5), 'hfarm': (3, 2, 1.6, 1.4), 'hnode': (2, 1, 2.0, 1.5), 'hturret': (1, 1, 1.0, 1.0), 'hsam': (2, 1, 1.0, 1.0),
}
DEF_TURRETS = {'pturret': 52, 'paa': 52, 'hturret': 52, 'hsam': 60}
ICON = (64, 48)

def building_geom(bid, w=None, h=None, height=None):
    """Returns (image W, image H, anchor row from top). The anchor is the footprint centre on the ground."""
    if bid is not None and bid in BUILDINGS:
        w, h, height, _ = BUILDINGS[bid]
    elif bid is not None:
        w, h, height = CITY[bid]
    W = (w + h) * 24 + 24
    above = (w + h) * 6 + height * HEIGHT_PX + 14
    below = (w + h) * 6 + 10
    H = int(round(above + below)); H += H % 2
    return W, H, int(round(above))

def seq_offset(bid):
    W, H, cy = building_geom(bid)
    return (0, H // 2 - cy)

# neutral city skyline buildings (actors): id -> (w, h, height in cells)
CITY = {}
for k, (w, h, hts) in enumerate(((1, 1, (1.6, 2.6, 4.0)), (2, 1, (1.4, 3.0)), (1, 2, (1.4, 3.2)), (2, 2, (2.2, 4.4, 6.0, 3.0)),
                                 (3, 2, (1.8, 3.6, 5.2)), (2, 3, (1.8, 3.8, 5.0)), (3, 3, (2.4, 5.5, 7.5)))):
    for j, ht in enumerate(hts):
        CITY['cb%d%d%s' % (w, h, 'abcd'[j])] = (w, h, ht)
