#!/usr/bin/env python3
"""0.3.0 rubble/scorch smudges as 48x24 iso diamonds: broken concrete chunks, rebar, embers on scorched asphalt (procedural)."""
import os, sys, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, '/workspace/cyber-rts/gen')
from pngmeta import save_sheet
from spec import OUT
BITS = os.path.join(OUT, 'bits')
SS = 4; W, H = 48 * SS, 24 * SS
yy, xx = np.mgrid[0:H, 0:W]
DIAM = (np.abs(xx + 0.5 - W / 2) / (W / 2) + np.abs(yy + 0.5 - H / 2) / (H / 2))

def scorch_layer(r, strength):
    n = np.asarray(Image.fromarray((np.random.RandomState(r.randint(0, 9999)).rand(6, 12) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
    a = np.clip((1.0 - DIAM) * 2.2 + (n - 0.5) * 1.2, 0, 1) * strength
    img = np.zeros((H, W, 4), np.float32); img[..., 0] = 10; img[..., 1] = 9; img[..., 2] = 9; img[..., 3] = a * 235
    return Image.fromarray(img.astype(np.uint8), 'RGBA')

def chunk(d, r, cx, cy, s, lit):
    # iso-ish block: top face lighter, two side faces darker
    w = s * r.uniform(0.8, 1.6); h = s * r.uniform(0.4, 0.9); t = s * r.uniform(0.3, 0.8)
    base = r.randint(60, 105); top = tuple(min(255, int(base * lit)) for _ in range(3))
    top = (top[0], top[1], min(255, top[2] + 8))
    pts_top = [(cx - w, cy - t), (cx, cy - t - h * 0.5), (cx + w, cy - t), (cx, cy - t + h * 0.5)]
    d.polygon([(cx - w, cy - t), (cx, cy - t + h * 0.5), (cx, cy + h * 0.5), (cx - w, cy)], fill=(int(base * 0.55),) * 3 + (255,))
    d.polygon([(cx + w, cy - t), (cx, cy - t + h * 0.5), (cx, cy + h * 0.5), (cx + w, cy)], fill=(int(base * 0.38),) * 3 + (255,))
    d.polygon(pts_top, fill=top + (255,))

def rubble(seed, n_chunks, embers):
    r = random.Random(seed)
    img = scorch_layer(r, 0.9)
    d = ImageDraw.Draw(img, 'RGBA')
    pts = []
    for _ in range(n_chunks * 3):
        u, v = r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8)
        if abs(u) + abs(v) < 0.85: pts.append((W / 2 + u * W / 2 * 0.8, H / 2 + v * H / 2 * 0.8))
    pts = sorted(pts[:n_chunks], key=lambda p: p[1])
    for (x, y) in pts: chunk(d, r, x, y, r.uniform(2.5, 6) * SS * 0.5, r.uniform(1.2, 1.7))
    for _ in range(4):   # rebar
        x, y = r.choice(pts) if pts else (W / 2, H / 2)
        d.line([(x, y - 2 * SS), (x + r.uniform(-4, 4) * SS, y - r.uniform(3, 6) * SS)], fill=(70, 45, 35, 255), width=SS // 2)
    for _ in range(embers):
        x, y = W / 2 + r.uniform(-0.5, 0.5) * W / 2, H / 2 + r.uniform(-0.5, 0.5) * H / 2
        rr = r.uniform(0.6, 1.3) * SS
        d.ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=(255, r.randint(90, 160), 30, 230))
    a = np.asarray(img).copy(); a[..., 3] = np.where(DIAM <= 1.0, a[..., 3], 0)
    return Image.fromarray(a, 'RGBA').resize((48, 24), Image.LANCZOS)

def scorch(seed):
    r = random.Random(seed)
    img = scorch_layer(r, 0.75); d = ImageDraw.Draw(img, 'RGBA')
    for _ in range(6):
        x, y = W / 2 + r.uniform(-0.6, 0.6) * W / 2, H / 2 + r.uniform(-0.6, 0.6) * H / 2
        d.ellipse([x - 3 * SS, y - 1.5 * SS, x + 3 * SS, y + 1.5 * SS], fill=(4, 4, 4, 120))
    for _ in range(3):
        x, y = W / 2 + r.uniform(-0.4, 0.4) * W / 2, H / 2 + r.uniform(-0.4, 0.4) * H / 2
        d.ellipse([x - SS, y - SS * 0.6, x + SS, y + SS * 0.6], fill=(255, 120, 30, 160))
    a = np.asarray(img).copy(); a[..., 3] = np.where(DIAM <= 1.0, a[..., 3], 0)
    return Image.fromarray(a, 'RGBA').resize((48, 24), Image.LANCZOS)

if __name__ == '__main__':
    save_sheet([rubble(1, 9, 3), rubble(2, 12, 2), rubble(3, 7, 4)], os.path.join(BITS, 'crater.png'))
    save_sheet([scorch(10 + i) for i in range(4)], os.path.join(BITS, 'scorch.png'))
    print('rubble030 done')
