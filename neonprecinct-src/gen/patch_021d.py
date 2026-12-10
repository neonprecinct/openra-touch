# 0.2.1 tap-select fix: selection bounds were RA values (WDist 1024 = 34x17 px on this 1448-unit iso grid), far
# smaller than the 56-96 px sprites, so a finger tap on a vehicle's body usually missed it (and hit the city
# block behind). Size the boxes to the sprites (x px = WDist*48/1448, y px = WDist*24/1448).
import re, sys, os
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
R = os.path.join(MOD, 'rules')
d = open(os.path.join(R, 'defaults.yaml')).read()
if '# np021-bounds' not in d:
    d = d.replace('^Vehicle:\n', '^Vehicle:\n\t# np021-bounds\n', 1)
    d = re.sub(r'(\n\^Vehicle:\n(?:\t.*\n|\n)*?\tSelectable:\n)\t\tBounds: 1024, 1024\n', r'\1\t\tBounds: 1448, 2172, 0, -482\n', d, 1)
    d = re.sub(r'(\n\^Infantry:\n(?:\t.*\n|\n)*?\tSelectable:\n)\t\tBounds: 768, 853, 0, -256\n', r'\1\t\tBounds: 905, 1930, 0, -724\n', d, 1)
    open(os.path.join(R, 'defaults.yaml'), 'w').write(d)
u = open(os.path.join(R, 'units.yaml')).read()
BIG = ('ptruck', 'pmcv', 'hvan', 'hmcv', 'spider', 'rmech')
for a in BIG:
    m = re.search(r'\n%s:\n((?:\t.*\n|\n)*?)(?=\n[^\t\n]|\Z)' % a, u)
    if not m or 'np021-bounds' in m.group(1): continue
    body = m.group(1)
    if '\tSelectable:\n' in body:
        body = body.replace('\tSelectable:\n', '\tSelectable:\n\t\t# np021-bounds\n\t\tBounds: 1810, 2655, 0, -603\n', 1)
    else:
        body = body.rstrip('\n') + '\n\tSelectable:\n\t\t# np021-bounds\n\t\tBounds: 1810, 2655, 0, -603\n'
    u = u[:m.start(1)] + body + u[m.end(1):]
open(os.path.join(R, 'units.yaml'), 'w').write(u)
print('ok')
