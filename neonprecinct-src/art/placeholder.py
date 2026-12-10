import os, sys, math
from PIL import Image, ImageDraw
sys.path.insert(0, '/workspace/cyber-rts/gen'); sys.path.insert(0, '/workspace/cyber-rts/art')
from pngmeta import save_sheet
from spec import OUT
import manifest as A
B = os.path.join(OUT, 'bits')
def facing_frames(sz, n, col):
    fr = []
    for i in range(n):
        img = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        a = math.radians(90 + i * 360 / n); c = sz / 2
        d.ellipse([c - sz / 4, c - sz / 4, c + sz / 4, c + sz / 4], fill=col)
        d.line([c, c, c + math.cos(a) * sz / 2.5, c - math.sin(a) * sz / 2.5], fill=(255, 255, 255, 255), width=2)
        fr.append(img)
    return fr
def icon(col):
    img = Image.new('RGBA', A.ICON, col); return [img]
for v, (sz, t) in A.VEHICLES.items():
    if not os.path.exists(os.path.join(B, v + '.png')):
        save_sheet(facing_frames(sz, 32, (0, 160, 0, 255)), os.path.join(B, v + '.png'))
        save_sheet(facing_frames(sz, 32, (40, 40, 40, 255)), os.path.join(B, v + '.husk.png'))
        if t: save_sheet(facing_frames(A.TURRET_SIZE[v], 32, (0, 220, 0, 255)), os.path.join(B, v + '-turret.png'))
        save_sheet(icon((30, 40, 60, 255)), os.path.join(B, v + '-icon.png'))
for v, sz in A.AIRCRAFT.items():
    if not os.path.exists(os.path.join(B, v + '.png')):
        save_sheet(facing_frames(sz, 32, (0, 160, 0, 255)), os.path.join(B, v + '.png'))
        save_sheet(icon((30, 40, 60, 255)), os.path.join(B, v + '-icon.png'))
for v in A.INFANTRY:
    if not os.path.exists(os.path.join(B, v + '.png')):
        save_sheet(facing_frames(32, A.INF_TOTAL, (0, 160, 0, 255)), os.path.join(B, v + '.png'))
        save_sheet(icon((30, 40, 60, 255)), os.path.join(B, v + '-icon.png'))
for b in A.BUILDINGS:
    if not os.path.exists(os.path.join(B, b + '.png')):
        W, H, cy = A.building_geom(b)
        fr = []
        for i in range(2 + A.MAKE_FRAMES):
            img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
            w, h, up, off = A.BUILDINGS[b]
            d.rectangle([W / 2 - w * 12, cy - (h / 2 - off) * 24, W / 2 + w * 12, cy + (h / 2 + off) * 24], fill=(0, 140, 0, 255), outline=(255, 255, 255, 255))
            fr.append(img)
        save_sheet(fr, os.path.join(B, b + '.png'))
        if b in A.DEF_TURRETS: save_sheet(facing_frames(A.DEF_TURRETS[b], 32, (0, 220, 0, 255)), os.path.join(B, b + '-turret.png'))
        save_sheet(icon((30, 40, 60, 255)), os.path.join(B, b + '-icon.png'))
print('placeholders ok')
