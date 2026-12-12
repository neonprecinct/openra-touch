# Neon Precinct menu chrome: repaint every dialog.png panel with original charcoal / steel-blue / amber artwork.
import os, sys, random
from PIL import Image, ImageDraw
sys.path.insert(0, '/workspace/cyber-rts/gen')
from miniyaml import load
MOD = '/workspace/openra-android/src/mods/neonprecinct'
root = load(os.path.join(MOD, 'chrome.yaml')); byk = {n.key: n for n in root.children}
def image_of(n):
    while n is not None:
        for c in n.children:
            if c.key == 'Image': return c.value
        inh = [c.value for c in n.children if c.key == 'Inherits']
        n = byk.get(inh[0]) if inh else None
STEEL = (96, 116, 148); STEEL_HI = (150, 175, 215); STEEL_LO = (64, 78, 102); AMBER = (255, 190, 70); AMBER_LO = (190, 136, 44)
STYLE = {
 'button': ((34, 40, 58), STEEL), 'button-hover': ((46, 56, 82), STEEL_HI), 'button-pressed': ((18, 22, 32), STEEL_LO),
 'button-disabled': ((30, 31, 36), (62, 64, 72)), 'button-highlighted': ((58, 42, 14), AMBER), 'button-highlighted-pressed': ((38, 28, 10), AMBER_LO),
 'newsbutton-highlighted': ((58, 42, 14), AMBER), 'checkbox-hover': ((46, 56, 82), STEEL_HI), 'checkbox-disabled': ((30, 31, 36), (62, 64, 72)),
 'checkbox-highlighted': ((58, 42, 14), AMBER), 'observer-scrollpanel-button': ((34, 40, 58), STEEL),
 'observer-scrollpanel-button-pressed': ((18, 22, 32), STEEL_LO), 'observer-scrollpanel-button-disabled': ((30, 31, 36), (62, 64, 72)),
}
im = Image.open(os.path.join(MOD, 'uibits', 'dialog.png')).convert('RGBA'); d = ImageDraw.Draw(im)
def panel(x, y, w, h, fill, edge, b):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=fill + (255,))
    for k in range(max(1, b)): d.rectangle([x + k, y + k, x + w - 1 - k, y + h - 1 - k], outline=edge + (255,))
    # faint top sheen
    hi = tuple(min(255, c + 10) for c in fill)
    d.rectangle([x + b, y + b, x + w - 1 - b, y + b + max(1, h // 16)], fill=hi + (255,))
for n in root.children:
    pr = [c.value for c in n.children if c.key == 'PanelRegion']
    if not pr or image_of(n) != 'dialog.png': continue
    v = [int(t) for t in pr[0].split(',')]
    x, y, l, t, cw, ch, r_, b_ = v
    W, H = l + cw + r_, t + ch + b_
    if n.key in STYLE:
        f, e = STYLE[n.key]; panel(x, y, W, H, f, e, max(l, 2))
    elif n.key == 'dialog4':
        panel(x, y, W, H, (14, 16, 24), STEEL, 2)
        for (cx, cy) in ((x, y), (x + W - 6, y), (x, y + H - 6), (x + W - 6, y + H - 6)): d.rectangle([cx, cy, cx + 5, cy + 5], fill=AMBER + (255,))
    elif n.key == 'dialog5':
        d.rectangle([x, y, x + W - 1, y + H - 1], fill=(10, 12, 18, 255))
    elif n.key == 'mainmenu-border':
        d.rectangle([x, y, x + W - 1, y + H - 1], fill=(0, 0, 0, 0))
        for k, col in ((8, STEEL_LO), (10, STEEL), (14, (30, 36, 52))):
            d.rectangle([x + k, y + k, x + W - 1 - k, y + H - 1 - k], outline=col + (255,))
        for (cx, cy, sx, sy) in ((x + 6, y + 6, 1, 1), (x + W - 7, y + 6, -1, 1), (x + 6, y + H - 7, 1, -1), (x + W - 7, y + H - 7, -1, -1)):
            d.line([(cx, cy), (cx + sx * 28, cy)], fill=AMBER + (255,), width=3); d.line([(cx, cy), (cx, cy + sy * 28)], fill=AMBER + (255,), width=3)
# dialog background and borders
bg = (18, 20, 28); r = random.Random(7)
d.rectangle([1, 1, 480, 480], fill=bg + (255,))
for yy in range(1, 481, 3): d.line([(1, yy), (480, yy)], fill=(21, 23, 32, 255))
for _ in range(26):
    x0, y0 = r.randint(1, 470), r.randint(1, 470); L = r.randint(30, 140)
    if r.random() < 0.5: d.line([(x0, y0), (min(480, x0 + L), y0)], fill=(32, 40, 58, 255))
    else: d.line([(x0, y0), (x0, min(480, y0 + L))], fill=(32, 40, 58, 255))
    d.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], outline=(44, 56, 82, 255))
dlg = byk['dialog']
for c in dlg.get('Regions').children:
    if c.key == 'background': continue
    x, y, w, h = [int(t) for t in c.value.split(',')]
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(26, 30, 42, 255))
    if w < h:
        d.line([(x + w // 2, y), (x + w // 2, y + h - 1)], fill=STEEL + (255,), width=2)
    elif h < w:
        d.line([(x, y + h // 2), (x + w - 1, y + h // 2)], fill=STEEL + (255,), width=2)
    else:
        d.rectangle([x + 2, y + 2, x + w - 3, y + h - 3], fill=AMBER + (255,))
im.save(os.path.join(MOD, 'uibits', 'dialog.png'), optimize=True)
print('dialog chrome repainted')
