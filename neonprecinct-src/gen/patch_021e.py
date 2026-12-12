# 0.2.1 realistic lighting pass (render-only TerrainLighting; base ambient untouched at Intensity 1).
# Building/city-block neon used to sit on the actor centre, which tinted the whole sprite one flat colour.
# Now each building throws two soft coloured pools onto the streets in front of its two visible faces
# (cell +x and +y sides -> world (+724,+724) and (-724,+724) per cell), so light falls off across the pavement.
# Headlights become a two-pool forward cone. Streetlamps get a warmer, softer sodium pool.
import re, sys, os
sys.path.insert(0, '/workspace/cyber-rts/art')
import manifest as A
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
P = os.path.join(MOD, 'rules', 'lighting.yaml')
txt = open(P).read()
if '# np021e' in txt:
    print('already'); sys.exit()
blocks = re.split(r'\n(?=[^\t\n])', txt)
def size(a):
    if a in A.BUILDINGS: return A.BUILDINGS[a][:2]
    if a[:2] == 'tx' and 'cb' + a[2:] in A.CITY: return A.CITY['cb' + a[2:]][:2]
    if a in A.CITY: return A.CITY[a][:2]
    return None
def rng(s):
    m = re.match(r'(\d+)c(\d+)', s); return int(m.group(1)) * 1024 + int(m.group(2))
def wd(v): return '%dc%d' % (v // 1024, v % 1024)
out = []
for b in blocks:
    head = b.split('\n', 1)[0].rstrip(':')
    sz = size(head)
    m = re.search(r'\t(Dynamic)?TerrainLightSource@NEON:\n((?:\t\t.*\n?)+)', b)
    if sz and m:
        props = dict(re.findall(r'\t\t(\w+): (.*)', m.group(2)))
        w, h = sz
        R = max(2048, int(rng(props.get('Range', '3c0')) * 0.7))
        I = float(props.get('Intensity', '0.04'))
        tints = [float(props.get(k, '0.1')) for k in ('RedTint', 'GreenTint', 'BlueTint')]
        new = ''
        for tag, (cx, cy), side in (('POOLA', (0, h / 2 + 1.3), 0), ('POOLB', (w / 2 + 1.3, 0), 1)):
            wx = int(724 * (cx - cy)); wy = int(724 * (cx + cy))
            k = 1.0 if side == 0 else 0.75
            new += '\tDynamicTerrainLightSource@%s:\n\t\tWorldOffset: %d,%d,0\n\t\tRange: %s\n\t\tIntensity: %.3f\n' % (tag, wx, wy, wd(R), I * 1.2 * k)
            new += '\t\tRedTint: %.3f\n\t\tGreenTint: %.3f\n\t\tBlueTint: %.3f\n' % tuple(t * 0.75 * k for t in tints)
            new += '\t\tUpdateInterval: 50\n'
            if 'FlickerInterval' in props and side == 0:
                new += '\t\tFlickerInterval: %s\n\t\tFlickerLength: %s\n' % (props['FlickerInterval'], props.get('FlickerLength', '3'))
        b = b[:m.start()] + new + b[m.end():]
    if 'DynamicTerrainLightSource@HEADLIGHTS:' in b:
        hm = re.search(r'\tDynamicTerrainLightSource@HEADLIGHTS:\n((?:\t\t.*\n?)+)', b)
        props = dict(re.findall(r'\t\t(\w+): (.*)', hm.group(1)))
        cone = ''
        for tag, off, r, i in (('HEADLIGHTS', 1300, '1c512', 0.05), ('HEADLIGHTS2', 2500, '2c0', 0.035)):
            cone += '\tDynamicTerrainLightSource@%s:\n\t\tLocalOffset: %d,0,0\n\t\tRange: %s\n\t\tIntensity: %.3f\n\t\tRedTint: 0.20\n\t\tGreenTint: 0.19\n\t\tBlueTint: 0.15\n\t\tUpdateInterval: 3\n' % (tag, off, r, i)
        b = b[:hm.start()] + cone + b[hm.end():]
    out.append(b)
txt = '\n'.join(out)
txt = txt.replace('\tTerrainLightSource:\n\t\tRange: 2c768\n\t\tIntensity: 0.06\n\t\tRedTint: 0.34\n\t\tGreenTint: 0.21\n\t\tBlueTint: 0.06',
                  '\tTerrainLightSource:\n\t\tRange: 3c0\n\t\tIntensity: 0.05\n\t\tRedTint: 0.30\n\t\tGreenTint: 0.18\n\t\tBlueTint: 0.04')
txt = '# np021e realistic pools (see cyber-rts/gen/patch_021e.py)\n' + txt
txt = re.sub(r'\n{3,}', '\n\n', txt).rstrip('\n') + '\n'
open(P, 'w').write(txt)
print('ok', txt.count('POOLA'), 'buildings,', txt.count('HEADLIGHTS2'), 'vehicles')
