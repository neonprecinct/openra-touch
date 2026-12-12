#!/usr/bin/env python3
"""Procedural effect sprites, UI overlay sprites and cursors for Neon Precinct (original art)."""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, '/workspace/cyber-rts/gen')
from pngmeta import save_sheet
from spec import OUT
BITS = os.path.join(OUT, 'bits')
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(s): return ImageFont.truetype(FB, s)

def radial(size, cx, cy, r, col, alpha=1.0, power=1.5):
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(r, 1e-3)
    a = np.clip(1 - d, 0, 1) ** power * alpha
    out = np.zeros((size[1], size[0], 4), np.float32)
    out[..., 0] = col[0]; out[..., 1] = col[1]; out[..., 2] = col[2]; out[..., 3] = a * 255
    return out

def over(dst, src):
    a = src[..., 3:4] / 255.0
    dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a)
    dst[..., 3:4] = 255 * (a + dst[..., 3:4] / 255.0 * (1 - a))
    return dst

def add(dst, src):
    a = src[..., 3:4] / 255.0
    dst[..., :3] = np.clip(dst[..., :3] + src[..., :3] * a, 0, 255)
    dst[..., 3:4] = np.clip(dst[..., 3:4] + src[..., 3:4], 0, 255)
    return dst

def toimg(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def explosion(sz, n, seed, hot=(255, 230, 160), mid=(255, 120, 30), smoke=(40, 36, 40), lift=0.25):
    r = random.Random(seed); frames = []
    blobs = [(r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.15), r.uniform(0.25, 0.45)) for _ in range(9)]
    for f in range(n):
        t = f / (n - 1)
        a = np.zeros((sz, sz, 4), np.float32)
        grow = 0.35 + 0.65 * min(1, t * 2.2)
        for (bx, by, br) in blobs:
            cx = sz / 2 + bx * sz * grow; cy = sz * 0.55 + by * sz * grow - t * lift * sz
            rr = br * sz * 0.5 * grow * (1.1 if t > 0.5 else 1)
            if t > 0.45:
                k = (t - 0.45) / 0.55
                over(a, radial((sz, sz), cx, cy - k * sz * 0.1, rr * 1.15, smoke, alpha=0.85 * (1 - k * 0.9), power=0.9))
            fire_a = max(0.0, 1 - t * 1.25)
            if fire_a > 0:
                add(a, radial((sz, sz), cx, cy, rr, mid, alpha=fire_a, power=1.2))
                add(a, radial((sz, sz), cx, cy, rr * 0.55, hot, alpha=fire_a, power=1.4))
        frames.append(toimg(a))
    return frames

def piff():
    fr = []
    for f in range(4):
        a = np.zeros((16, 16, 4), np.float32)
        add(a, radial((16, 16), 8, 9, 3 + f * 1.5, (255, 220, 160), alpha=1 - f * 0.22))
        fr.append(toimg(a))
    return fr

def smoke(sz, n, seed, col=(70, 70, 80)):
    r = random.Random(seed); fr = []
    for f in range(n):
        t = f / (n - 1); a = np.zeros((sz, sz, 4), np.float32)
        for k in range(4):
            over(a, radial((sz, sz), sz / 2 + r.uniform(-2, 2), sz * 0.75 - t * sz * 0.45 - k * 2, sz * (0.18 + t * 0.2), col, alpha=0.55 * (1 - t * 0.8), power=1.0))
        fr.append(toimg(a))
    return fr

def fire(n=8):
    fr = []; r = random.Random(5)
    for f in range(n):
        a = np.zeros((32, 24, 4), np.float32)
        for k in range(5):
            cx = 12 + r.uniform(-4, 4); cy = 24 - k * 3 - r.uniform(0, 3)
            add(a, radial((24, 32), cx, cy, 6 - k * 0.8, (255, 110, 20), alpha=0.9))
            add(a, radial((24, 32), cx, cy + 1, 3 - k * 0.4, (255, 230, 150), alpha=0.9))
        fr.append(toimg(a))
    return fr

def beam_frames():
    """Orbital targeting beam: thin amber beam sweeping and a locking ring; drawn high so it reads at ground level."""
    W, H = 96, 220; gy = H - 30; fr = []
    for f in range(8):
        a = np.zeros((H, W, 4), np.float32)
        ring = 40 - (f % 8) * 3
        img = toimg(a); d = ImageDraw.Draw(img, 'RGBA')
        for rr, al in ((ring, 220), (ring - 10, 140)):
            d.ellipse([W / 2 - rr, gy - rr * 0.6, W / 2 + rr, gy + rr * 0.6], outline=(255, 170, 40, al), width=2)
        d.line([W / 2 - 46, gy, W / 2 + 46, gy], fill=(255, 190, 60, 120), width=1)
        d.line([W / 2, gy - 30, W / 2, gy + 30], fill=(255, 190, 60, 120), width=1)
        sway = math.sin(f / 8 * math.tau) * 10
        d.line([W / 2 + sway, 0, W / 2, gy], fill=(255, 200, 90, 150 + 10 * (f % 2)), width=2)
        img = Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(1.5)), img)
        fr.append(img)
    return fr

def flicker_frames():
    """Blackout warning: flickering blue grid lines over the district."""
    W, H = 160, 120; fr = []; r = random.Random(9)
    for f in range(8):
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
        on = (f % 3) != 2
        for i in range(0, W, 16):
            d.line([i, 0, i, H], fill=(70, 150, 255, 90 if on else 30), width=1)
        for j in range(0, H, 12):
            d.line([0, j, W, j], fill=(70, 150, 255, 90 if on else 30), width=1)
        for _ in range(4):
            x = r.randint(10, W - 10); y = r.randint(10, H - 10)
            d.line([x, y, x + r.randint(-20, 20), y + r.randint(-12, 12)], fill=(180, 220, 255, 230), width=2)
        d.ellipse([W / 2 - 60, H / 2 - 40, W / 2 + 60, H / 2 + 40], outline=(110, 180, 255, 200 if on else 80), width=2)
        fr.append(Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(1.2)), img))
    return fr

def orbital_hit():
    W, H = 200, 300; gy = H - 70; fr = []; ex = explosion(200, 18, 77, lift=0.15)
    for f in range(18):
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if f < 8:  # the rod / column of light
            d = ImageDraw.Draw(img, 'RGBA'); w = 6 + f * 3
            d.rectangle([W / 2 - w, 0, W / 2 + w, gy], fill=(255, 200, 110, 230 - f * 20))
            d.rectangle([W / 2 - w / 3, 0, W / 2 + w / 3, gy], fill=(255, 250, 230, 255))
            img = Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(5)), img)
        e = ex[f]
        img.alpha_composite(e, (0, gy - 130))
        if f < 12:
            d = ImageDraw.Draw(img, 'RGBA'); rr = 20 + f * 9
            d.ellipse([W / 2 - rr, gy - rr * 0.55, W / 2 + rr, gy + rr * 0.55], outline=(255, 210, 120, max(0, 230 - f * 18)), width=4)
        fr.append(img)
    return fr

def bolt(d, x0, y0, x1, y1, r, col, w):
    pts = [(x0, y0)]; n = 7
    for i in range(1, n):
        t = i / n; pts.append((x0 + (x1 - x0) * t + r.uniform(-10, 10), y0 + (y1 - y0) * t + r.uniform(-8, 8)))
    pts.append((x1, y1)); d.line(pts, fill=col, width=w)

def blackout_hit():
    W, H = 200, 200; fr = []; r = random.Random(3); ex = explosion(200, 18, 91, hot=(220, 240, 255), mid=(60, 140, 255), smoke=(30, 34, 50))
    for f in range(18):
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        img.alpha_composite(ex[f], (0, 0))
        d = ImageDraw.Draw(img, 'RGBA')
        if f < 14:
            for _ in range(7):
                a = r.uniform(0, math.tau); L = r.uniform(40, 95)
                bolt(d, W / 2, H * 0.55, W / 2 + math.cos(a) * L, H * 0.55 + math.sin(a) * L * 0.6, r, (170, 210, 255, 240), 2)
            rr = 15 + f * 7
            d.ellipse([W / 2 - rr, H * 0.55 - rr * 0.6, W / 2 + rr, H * 0.55 + rr * 0.6], outline=(120, 190, 255, max(0, 240 - f * 16)), width=3)
        fr.append(Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(1.0)), img))
    return fr

def sparks():
    W, H = 220, 150; fr = []; r = random.Random(12)
    pts = [(r.uniform(20, W - 20), r.uniform(20, H - 20)) for _ in range(9)]
    for f in range(12):
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
        for (x, y) in pts:
            if r.random() < 0.7:
                for _ in range(3): bolt(d, x, y, x + r.uniform(-25, 25), y + r.uniform(-18, 18), r, (150, 200, 255, 230), 2)
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(230, 245, 255, 255))
        fr.append(Image.alpha_composite(img.filter(ImageFilter.GaussianBlur(1.4)), img))
    return fr

def muzzle():
    fr = []
    for f in range(3):
        a = np.zeros((24, 24, 4), np.float32)
        add(a, radial((24, 24), 12, 12, 9 - f * 2.5, (255, 200, 110), alpha=1.0 - f * 0.25, power=1.6))
        add(a, radial((24, 24), 12, 12, 4 - f, (255, 255, 230), alpha=1.0))
        fr.append(toimg(a))
    return fr

def shell():
    a = np.zeros((8, 8, 4), np.float32); add(a, radial((8, 8), 4, 4, 3, (255, 230, 170), power=1.0)); return [toimg(a)]

def rocket():
    fr = []
    for i in range(32):
        img = Image.new('RGBA', (24, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
        ang = math.radians(90 + i * 360 / 32)  # facing 0 = north, counter-clockwise
        dx, dy = math.cos(ang), -math.sin(ang)
        d.line([12 - dx * 6, 12 - dy * 6, 12 + dx * 6, 12 + dy * 6], fill=(200, 205, 215, 255), width=3)
        d.ellipse([12 - dx * 8 - 2, 12 - dy * 8 - 2, 12 - dx * 8 + 2, 12 - dy * 8 + 2], fill=(255, 180, 70, 255))
        fr.append(img)
    return fr

def smudges(kind):
    fr = []; r = random.Random(1 if kind == 'scorch' else 2)
    for k in range(4 if kind == 'scorch' else 3):
        a = np.zeros((24, 24, 4), np.float32)
        for _ in range(5):
            over(a, radial((24, 24), 12 + r.uniform(-4, 4), 12 + r.uniform(-4, 4), r.uniform(5, 10), (8, 8, 10), alpha=0.6, power=0.8))
        if kind == 'crater':
            over(a, radial((24, 24), 12, 12, 6, (2, 2, 3), alpha=0.8, power=0.5))
        fr.append(toimg(a))
    return fr

def pips():
    cols = [(40, 44, 52), (80, 200, 255), (255, 200, 60), (150, 155, 165), (240, 70, 70), (90, 140, 255)]
    fr = []
    for c in cols:
        img = Image.new('RGBA', (6, 6), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 5, 5], fill=(10, 10, 12, 255)); d.rectangle([1, 1, 4, 4], fill=c + (255,))
        fr.append(img)
    return fr

def groups():
    fr = []
    for i in range(10):
        img = Image.new('RGBA', (10, 12), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.text((5, 6), str(i), font=font(10), fill=(255, 200, 80, 255), anchor='mm', stroke_width=1, stroke_fill=(0, 0, 0, 255))
        fr.append(img)
    return fr

def label(text, w, h, col=(255, 200, 80), bg=(20, 24, 34)):
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=3, fill=bg + (230,), outline=col + (255,))
    d.text((w / 2, h / 2), text, font=font(max(7, h - 6)), fill=col + (255,), anchor='mm')
    return img

def clockf(n=32, sz=64, offy=0):
    fr = []
    for i in range(n):
        img = Image.new('RGBA', (sz, sz - 16 if sz == 64 else sz), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
        w, h = img.size
        ang = 360 * i / n
        d.pieslice([w / 2 - 40, h / 2 - 40, w / 2 + 40, h / 2 + 40], -90 + ang, 270, fill=(8, 10, 16, 150))
        fr.append(img)
    return fr

def iconize(text, col, glyph):
    img = Image.new('RGBA', (64, 48), (18, 22, 32, 255)); d = ImageDraw.Draw(img, 'RGBA')
    for y in range(48): d.line([0, y, 64, y], fill=(18 + y // 4, 22 + y // 4, 34 + y // 3, 255))
    glyph(d)
    d.rectangle([0, 0, 63, 47], outline=(96, 116, 148, 255))
    return img

def power_icons():
    def orb(d):
        d.line([32, 0, 32, 34], fill=(255, 200, 90, 255), width=4)
        d.ellipse([16, 30, 48, 42], outline=(255, 170, 40, 255), width=3)
        d.ellipse([28, 3, 36, 11], fill=(220, 230, 255, 255))
    def blk(d):
        r = random.Random(4)
        for _ in range(4): bolt(d, 32, 6, 32 + r.uniform(-24, 24), 42, r, (140, 200, 255, 255), 2)
        d.rectangle([24, 18, 40, 30], outline=(120, 180, 255, 255), width=2)
    return iconize('', None, orb), iconize('', None, blk)

def poster(col, glyph):
    img = Image.new('RGBA', (40, 30), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    d.rounded_rectangle([0, 0, 39, 29], radius=4, fill=(10, 12, 18, 220), outline=col + (255,), width=2)
    glyph(d); return img

def cursors():
    fr = []
    def base(): return Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    W = (240, 240, 248, 255); A = (255, 190, 70, 255); K = (0, 0, 0, 255); R = (240, 70, 70, 255); B = (90, 170, 255, 255)
    img = base(); d = ImageDraw.Draw(img)
    d.polygon([(4, 4), (4, 24), (9, 19), (13, 28), (16, 27), (12, 18), (19, 18)], fill=W, outline=K); fr.append(img)
    for ang in (90, 45, 0, -45, -90, -135, 180, 135):
        img = base(); d = ImageDraw.Draw(img); a = math.radians(ang)
        cx, cy = 16, 16; tip = (cx + math.cos(a) * 12, cy - math.sin(a) * 12)
        l = (cx + math.cos(a + 2.5) * 9, cy - math.sin(a + 2.5) * 9); r = (cx + math.cos(a - 2.5) * 9, cy - math.sin(a - 2.5) * 9)
        d.polygon([tip, l, r], fill=A, outline=K); fr.append(img)
    def ring(col, cross=True):
        img = base(); d = ImageDraw.Draw(img)
        d.ellipse([6, 6, 26, 26], outline=K, width=4); d.ellipse([7, 7, 25, 25], outline=col, width=2)
        if cross:
            for (x0, y0, x1, y1) in ((16, 2, 16, 10), (16, 22, 16, 30), (2, 16, 10, 16), (22, 16, 30, 16)): d.line([x0, y0, x1, y1], fill=col, width=2)
        return img
    fr.append(ring(W))            # select
    fr.append(ring(B, False))     # move
    fr.append(ring(R))            # attack
    img = ring(A, False); ImageDraw.Draw(img).polygon([(12, 10), (22, 16), (12, 22)], fill=A); fr.append(img)  # enter
    img = ring(A, False); ImageDraw.Draw(img).rectangle([11, 11, 21, 21], outline=A, width=2); fr.append(img)  # deploy
    img = base(); ImageDraw.Draw(img).text((16, 16), '$', font=font(20), fill=A, anchor='mm', stroke_width=2, stroke_fill=K); fr.append(img)  # sell
    img = base(); d = ImageDraw.Draw(img); d.line([8, 24, 22, 10], fill=A, width=4); d.ellipse([18, 5, 28, 15], outline=A, width=3); fr.append(img)  # repair
    img = base(); d = ImageDraw.Draw(img); d.polygon([(18, 3), (8, 18), (15, 18), (12, 29), (24, 13), (17, 13)], fill=A, outline=K); fr.append(img)  # power
    img = ring(B, False); ImageDraw.Draw(img).text((16, 16), 'C', font=font(12), fill=B, anchor='mm'); fr.append(img)  # capture
    img = ring(A); d = ImageDraw.Draw(img); d.ellipse([12, 12, 20, 20], fill=A); fr.append(img)  # nuke
    img = ring(R, False); ImageDraw.Draw(img).line([9, 9, 23, 23], fill=R, width=3); fr.append(img)  # blocked
    fr.append(ring(B))  # ability
    img = ring(W, False); ImageDraw.Draw(img).polygon([(16, 9), (23, 13), (21, 22), (16, 25), (11, 22), (9, 13)], outline=W); fr.append(img)  # guard
    return fr

def shroud_tiles(alpha_max):
    fr = []
    for e in range(1, 16):
        tl, tr, br, bl = [(e >> i) & 1 for i in range(4)]
        yy, xx = np.mgrid[0:24, 0:24] / 23.0
        v = tl * (1 - xx) * (1 - yy) + tr * xx * (1 - yy) + br * xx * yy + bl * (1 - xx) * yy
        v = np.clip((v - 0.15) / 0.7, 0, 1); v = v * v * (3 - 2 * v)
        a = np.zeros((24, 24, 4), np.uint8); a[..., 3] = (v * alpha_max).astype(np.uint8)
        a[..., 0] = 2; a[..., 1] = 3; a[..., 2] = 6
        fr.append(Image.fromarray(a, 'RGBA'))
    return fr

def data_res():
    """Data credit cells: glowing floor grates with cyan/blue data light. 4 densities x 3 variants."""
    fr = []
    for dens in range(4):
        for v in range(3):
            r = random.Random(dens * 10 + v)
            img = Image.new('RGBA', (24, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
            n = 2 + dens * 2
            for _ in range(n):
                x = r.randint(2, 18); y = r.randint(2, 18); s = r.randint(3, 5)
                d.rectangle([x, y, x + s, y + s], fill=(20, 40, 70, 255), outline=(60, 160, 255, 255))
                d.point((x + s // 2, y + s // 2), fill=(200, 240, 255, 255))
            glow = img.filter(ImageFilter.GaussianBlur(2))
            fr.append(Image.alpha_composite(glow, img))
    return fr

def dterm():
    fr = []
    for f in range(7):
        img = Image.new('RGBA', (24, 36), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
        d.rectangle([5, 10, 19, 33], fill=(28, 32, 44, 255), outline=(90, 110, 140, 255))
        d.rectangle([7, 13, 17, 21], fill=(40, 150, 255, 255) if f == 0 else (40 + f * 20, 150 + f * 12, 255, 255))
        d.rectangle([3, 30, 21, 35], fill=(20, 22, 28, 255))
        for k in range(3): d.line([8, 24 + k * 2, 16, 24 + k * 2], fill=(255, 190, 70, 200))
        if f > 0:
            glow = Image.new('RGBA', (24, 36), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.ellipse([2, 6, 22, 26], fill=(60, 160, 255, 40 + f * 12))
            img = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3)), img)
        fr.append(img)
    return fr

def simple(text, col, size=(24, 24)):
    img = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.text((size[0] / 2, size[1] / 2), text, font=font(12), fill=col + (255,), anchor='mm', stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return img

def main():
    os.makedirs(BITS, exist_ok=True)
    S = lambda fr, name, **k: save_sheet(fr, os.path.join(BITS, name), **k)
    S(piff(), 'piff.png')
    S(explosion(32, 8, 1), 'expl_s.png'); S(explosion(48, 10, 2), 'expl_m.png'); S(explosion(80, 12, 3), 'expl_l.png')
    S(orbital_hit(), 'orbital_hit.png'); S(blackout_hit(), 'blackout_hit.png'); S(sparks(), 'blackout_sparks.png')
    S(beam_frames(), 'targetbeam.png'); S(flicker_frames(), 'gridflicker.png')
    S(smoke(32, 10, 4), 'smoke.png'); S(smoke(16, 6, 5, (90, 90, 100)), 'smoke_s.png'); S(fire(), 'fire.png')
    S(shell(), 'shell.png'); S(rocket(), 'rocket.png'); S(muzzle(), 'muzzle.png')
    S(smudges('scorch'), 'scorch.png'); S(smudges('crater'), 'crater.png')
    S(pips(), 'pips.png'); S(groups(), 'groups.png'); S([label('PRI', 22, 10)], 'tag-primary.png')
    S(clockf(), 'clock.png')
    S([simple('OFF', (255, 190, 70), (26, 16)), simple('OFF', (120, 120, 130), (26, 16))], 'poweroff.png')
    wr = Image.new('RGBA', (24, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(wr); d.line([6, 18, 16, 8], fill=(255, 190, 70, 255), width=3); d.ellipse([13, 3, 21, 11], outline=(255, 190, 70, 255), width=2)
    S([wr, Image.new('RGBA', (24, 24), (0, 0, 0, 0))], 'repair.png')
    flags = []
    for f in range(4):
        img = Image.new('RGBA', (16, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.line([3, 2, 3, 22], fill=(200, 200, 210, 255), width=2); d.polygon([(4, 3), (14, 6 + (f % 2)), (4, 10)], fill=(255, 190, 70, 255)); flags.append(img)
    S(flags, 'rallyflag.png')
    circ = []
    for f in range(8):
        img = Image.new('RGBA', (48, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); rr = 6 + f * 2.5
        d.ellipse([24 - rr, 16 - rr * 0.6, 24 + rr, 16 + rr * 0.6], outline=(255, 190, 70, 255 - f * 28), width=2); circ.append(img)
    S(circ, 'circles.png')
    ar = Image.new('RGBA', (24, 24), (0, 0, 0, 0)); ImageDraw.Draw(ar).polygon([(4, 4), (20, 4), (12, 20)], fill=(255, 190, 70, 255), outline=(0, 0, 0, 255)); S([ar], 'arrow.png')
    S(clockf(32, 48), 'beaconclock.png')
    o, b = power_icons(); S([o], 'power-orbital.png'); S([b], 'power-blackout.png')
    S([poster((255, 170, 40), lambda d: (d.line([20, 2, 20, 22], fill=(255, 200, 90, 255), width=3), d.ellipse([10, 19, 30, 27], outline=(255, 170, 40, 255), width=2)))], 'poster-orbital.png')
    S([poster((110, 180, 255), lambda d: (d.line([12, 4, 20, 14, 16, 16, 26, 26], fill=(150, 210, 255, 255), width=2)))], 'poster-blackout.png')
    mf = []
    for f in range(5):
        img = Image.new('RGBA', (24, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); rr = 10 - f * 2
        d.ellipse([12 - rr, 12 - rr * 0.7, 12 + rr, 12 + rr * 0.7], outline=(255, 255, 255, 200), width=2); mf.append(img)
    S(mf, 'moveflash.png')
    ov = []
    for c in ((90, 170, 255, 110), (240, 60, 60, 120), (255, 190, 70, 120)):
        img = Image.new('RGBA', (24, 24), c); ImageDraw.Draw(img).rectangle([0, 0, 23, 23], outline=c[:3] + (220,)); ov.append(img)
    S(ov, 'overlay.png')
    rk = []
    for i in range(4):
        img = Image.new('RGBA', (10, 10), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        for k in range(min(i + 1, 3)):
            d.line([1, 8 - k * 3, 5, 5 - k * 3, 9, 8 - k * 3], fill=(255, 200, 70, 255) if i < 3 else (255, 255, 255, 255), width=2)
        rk.append(img)
    S(rk, 'rank.png')
    S([simple('+', (255, 200, 70), (24, 24 + f * 0)) for f in range(8)], 'levelup.png')
    S([simple('S', (255, 190, 70))], 'mpspawn.png'); S([simple('W', (90, 170, 255))], 'waypoint.png'); S([simple('C', (200, 200, 210))], 'camera.png')
    S(data_res(), 'data.png'); S(dterm(), 'dterm.png')
    S(shroud_tiles(255), 'shroud.png'); S(shroud_tiles(130), 'fog.png')
    S(cursors(), 'cursors.png')
    print('effects done')

if __name__ == '__main__':
    main()
