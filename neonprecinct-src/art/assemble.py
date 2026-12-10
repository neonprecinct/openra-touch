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
        frames.append(im)
    save_sheet(frames, os.path.join(BITS, sheet + '.png'))
    shutil.rmtree(os.path.join(TMP, sheet))
    print('sheet', sheet, j['n'])
