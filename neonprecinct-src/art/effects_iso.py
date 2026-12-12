# Iso versions of shroud/fog and the data-resource sheet (rendered tiles from tile_render.py).
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, '/workspace/cyber-rts/gen')
from pngmeta import save_sheet
from spec import OUT
BITS = os.path.join(OUT, 'bits'); RAW = '/workspace/cyber-rts/art/tmp/tiles'
def shroud_iso(alpha_max):
    fr = []
    yy, xx = np.mgrid[0:24, 0:48]
    sx = xx + 0.5 - 24; sy = yy + 0.5 - 12
    a = sx / 48 + sy / 24 + 0.5; b = -sx / 48 + sy / 24 + 0.5
    inside = (np.abs(sx) / 24 + np.abs(sy) / 12) <= 1.0 + 1 / 24
    a = np.clip(a, 0, 1); b = np.clip(b, 0, 1)
    for e in range(1, 16):
        tl, tr, br, bl = [(e >> i) & 1 for i in range(4)]
        v = tl * (1 - a) * (1 - b) + tr * a * (1 - b) + br * a * b + bl * (1 - a) * b
        v = np.clip((v - 0.15) / 0.7, 0, 1); v = v * v * (3 - 2 * v)
        if e == 15: v = np.ones_like(v)
        img = np.zeros((24, 48, 4), np.uint8); img[..., 3] = np.where(inside, v * alpha_max, 0).astype(np.uint8)
        img[..., 0] = 2; img[..., 1] = 3; img[..., 2] = 6
        fr.append(Image.fromarray(img, 'RGBA'))
    return fr
save_sheet(shroud_iso(255), os.path.join(BITS, 'shroud.png'))
save_sheet(shroud_iso(150), os.path.join(BITS, 'fog.png'))
fr = [Image.open(os.path.join(RAW, 't_data_%d.png' % i)).convert('RGBA').resize((48, 36), Image.LANCZOS) for i in range(12)]
save_sheet(fr, os.path.join(BITS, 'data.png'))
print('iso effects ok')
