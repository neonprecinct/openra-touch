# 0.3.0: units render 1.4x bigger -> scale muzzle/turret/trail offsets and selection boxes to match; brighter streetlamps.
import re, sys, os
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
R = os.path.join(MOD, 'rules'); S = 1.4
def sc(m):
    vals = [v.strip() for v in m.group(2).split(',')]
    out = []
    for i in range(0, len(vals), 3):
        out += [str(int(round(int(v) * S))) for v in vals[i:i + 3]]
    return m.group(1) + ', '.join(out) if ', ' in m.group(2) else m.group(1) + ','.join(out)
u = open(os.path.join(R, 'units.yaml')).read()
if '# np030-scaled' not in u:
    def fix_vec(m):
        vals = [v.strip() for v in m.group(2).split(',')]
        if len(vals) % 3 or not all(re.fullmatch(r'-?\d+', v) for v in vals): return m.group(0)
        trips = [', '.join if False else None]
        parts = []
        for i in range(0, len(vals), 3): parts.append(','.join(str(int(round(int(v) * S))) for v in vals[i:i + 3]))
        return m.group(1) + ', '.join(parts)
    u = re.sub(r'(\t\t(?:LocalOffset|Offset|Offsets): )([-\d, ]+)$', fix_vec, u, flags=re.M)
    u = re.sub(r'(\t\t# np021-bounds\n\t\tBounds: )1810, 2655, 0, -603', r'\g<1>2534, 3717, 0, -844', u)
    u = '# np030-scaled (patch_030.py)\n' + u
    open(os.path.join(R, 'units.yaml'), 'w').write(u)
d = open(os.path.join(R, 'defaults.yaml')).read()
if '# np030' not in d:
    d = d.replace('\t\tBounds: 1448, 2172, 0, -482\n', '\t\tBounds: 2027, 3041, 0, -675\n', 1)
    d = d.replace('\t\tBounds: 905, 1930, 0, -724\n\t\tDecorationBounds: 512, 768, 0, -341\n', '\t\tBounds: 1267, 2702, 0, -1014\n\t\tDecorationBounds: 717, 1075, 0, -477\n', 1)
    d = re.sub(r'(\n\^NeutralPlane:\n(?:\t.*\n|\n)*?\tSelectable:\n)\t\tBounds: 1024, 1024\n', r'\1\t\tBounds: 2048, 2048, 0, -1024\n', d, 1)
    d = '# np030\n' + d
    open(os.path.join(R, 'defaults.yaml'), 'w').write(d)
L = open(os.path.join(R, 'lighting.yaml')).read()
if '# np030' not in L:
    L = L.replace('streetlamp:\n', '# np030 brighter streetlamp pools\nstreetlamp:\n', 1)
    L = re.sub(r'(streetlamp:\n(?:\t.*\n)*?\tTerrainLightSource:\n)\t\tRange: 3c0\n\t\tIntensity: 0.05\n\t\tRedTint: 0.30\n\t\tGreenTint: 0.18\n\t\tBlueTint: 0.04\n',
               r'\1\t\tRange: 4c0\n\t\tIntensity: 0.11\n\t\tRedTint: 0.34\n\t\tGreenTint: 0.24\n\t\tBlueTint: 0.10\n', L, 1)
    open(os.path.join(R, 'lighting.yaml'), 'w').write(L)
print('patch_030 ok')
