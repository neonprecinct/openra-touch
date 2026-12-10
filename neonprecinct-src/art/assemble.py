# Assemble raw Blender frames into OpenRA PngSheet sprites, then delete the raw frames.
import sys, os, json, shutil
from PIL import Image, ImageDraw
sys.path.insert(0, '/workspace/cyber-rts/gen'); sys.path.insert(0, os.path.dirname(__file__))
from pngmeta import save_sheet
from spec import OUT
TMP = os.path.join(os.path.dirname(__file__), 'tmp')
BITS = os.path.join(OUT, 'bits')
def icon_bg(w, h, fac):
    bg = Image.new('RGBA', (w, h), (10, 12, 20, 255)); d = ImageDraw.Draw(bg)
    for y in range(h): d.line([(0, y), (w, y)], fill=(12 + y // 3, 14 + y // 4, 26 + y // 2, 255))
    for x in range(0, w, 8): d.line([(x, 0), (x, h)], fill=(22, 26, 42, 255))
    col = (46, 123, 255, 255) if fac == 'police' else (255, 47, 208, 255)
    d.rectangle([0, 0, w - 1, h - 1], outline=col); d.rectangle([1, 1, w - 2, h - 2], outline=(30, 34, 52, 255))
    return bg
import numpy as np
from PIL import ImageFilter
def bloom(im, gain=0.55, radius=1.6):
    """0.2.1: subtle bloom around emissive pixels (neon, windows, lights); team-green remap pixels never glow."""
    a = np.asarray(im).astype(np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3]
    mx = rgb.max(-1); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    green = (g > r * 1.3) & (g > b * 1.3)
    src = np.where((mx > 0.72) & ~green, 1.0, 0.0) * al
    s = np.dstack([rgb * src[..., None], src])
    blur = np.asarray(Image.fromarray((s * 255).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(radius))).astype(np.float32) / 255.0
    bc, ba = blur[..., :3], blur[..., 3]
    pre = rgb * al[..., None]
    pre = 1 - (1 - pre) * (1 - gain * bc)
    na = np.maximum(al, np.clip(gain * ba * 1.2, 0, 1))
    na = np.where(green & (al > 0), al, na)
    out = np.where(na[..., None] > 1e-4, pre / np.maximum(na[..., None], 1e-4), 0)
    out = np.where(green[..., None] & (al[..., None] > 0), rgb, np.clip(out, 0, 1))
    return Image.fromarray(np.dstack([out, na]).__mul__(255).astype(np.uint8), 'RGBA')
POLICE = ('riot', 'peng', 'intc', 'papc', 'swat', 'rmech', 'pdrone', 'ptruck', 'pmcv')
for sheet in sorted(os.listdir(TMP)):
    jf = os.path.join(TMP, sheet, 'job.json')
    if not os.path.exists(jf): continue
    j = json.load(open(jf))
    frames = []
    for i in range(j['n']):
        im = Image.open(os.path.join(TMP, sheet, '%04d.png' % i)).convert('RGBA').resize((j['w'], j['h']), Image.LANCZOS)
        if j['kind'] == 'icon':
            base = sheet[:-5]
            fac = 'police' if base in POLICE or base[0] == 'p' else 'hackers'
            bg = icon_bg(j['w'], j['h'], fac); bg.alpha_composite(im); im = bg
        else:
            im = bloom(im)
            if sheet.endswith('.husk'):
                # 0.2.1: drop faint shadow-catcher noise that showed as a dithered box in game
                ha = np.asarray(im).copy(); ha[..., 3] = np.where(ha[..., 3] < 16, 0, ha[..., 3]); im = Image.fromarray(ha, 'RGBA')
        frames.append(im)
    save_sheet(frames, os.path.join(BITS, sheet + '.png'))
    shutil.rmtree(os.path.join(TMP, sheet))
    print('sheet', sheet, j['n'])
