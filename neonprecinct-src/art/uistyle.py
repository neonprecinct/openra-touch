# Restyle copied OpenRA chrome bitmaps to the Neon Precinct palette and replace all faction/logo art with original drawings.
import numpy as np, colorsys, os, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
UI = '/workspace/openra-android/src/mods/neonprecinct/uibits'
def recolor(img):
    a = np.asarray(img.convert('RGBA')).astype(np.float32) / 255
    rgb = a[..., :3]; mx = rgb.max(-1); mn = rgb.min(-1); v = mx; d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.zeros_like(mx)
    m = d > 1e-6
    hr = ((g - b) / np.maximum(d, 1e-6)) % 6; hg = (b - r) / np.maximum(d, 1e-6) + 2; hb = (r - g) / np.maximum(d, 1e-6) + 4
    h = np.where(mx == r, hr, np.where(mx == g, hg, hb)) / 6; h = np.where(m, h, 0)
    red = (h < 0.07) | (h > 0.9); gold = (h >= 0.07) & (h < 0.2); green = (h >= 0.2) & (h < 0.45); blue = (h >= 0.45) & (h <= 0.9)
    nh = np.where(red, 0.64, np.where(gold, 0.09, np.where(green, 0.53, np.where(blue, 0.53, h))))
    ns = np.where(red, s * 0.55, np.where(green, s * 0.8, s))
    nv = np.where(red, v * 0.62, v)
    i = np.floor(nh * 6) % 6; f = nh * 6 - np.floor(nh * 6)
    p = nv * (1 - ns); q = nv * (1 - f * ns); t = nv * (1 - (1 - f) * ns)
    out = np.zeros_like(rgb)
    for k, (R, G, B) in enumerate(((nv, t, p), (q, nv, p), (p, nv, t), (p, q, nv), (t, p, nv), (nv, p, q))):
        sel = i == k
        out[..., 0] = np.where(sel, R, out[..., 0]); out[..., 1] = np.where(sel, G, out[..., 1]); out[..., 2] = np.where(sel, B, out[..., 2])
    a[..., :3] = out
    return Image.fromarray((a * 255).clip(0, 255).astype(np.uint8), 'RGBA')

def glow_layer(size, draw_fn, blur):
    l = Image.new('RGBA', size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(l))
    g = l.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(Image.alpha_composite(Image.new('RGBA', size, (0, 0, 0, 0)), g), l)

def badge(sz, col, kind):
    S = sz * 4
    def dr(d):
        c = S / 2
        if kind == 'police':
            pts = [(c, S * 0.08), (S * 0.86, S * 0.22), (S * 0.8, S * 0.62), (c, S * 0.92), (S * 0.2, S * 0.62), (S * 0.14, S * 0.22)]
            d.polygon(pts, fill=(18, 22, 34, 255), outline=col + (255,), width=S // 28)
            star = []
            for k in range(10):
                rr = S * (0.24 if k % 2 == 0 else 0.1); an = -math.pi / 2 + k * math.pi / 5
                star.append((c + rr * math.cos(an), S * 0.48 + rr * math.sin(an)))
            d.polygon(star, fill=(255, 190, 60, 255))
        else:
            d.ellipse([S * 0.12, S * 0.12, S * 0.88, S * 0.88], fill=(20, 12, 28, 255), outline=col + (255,), width=S // 28)
            for k in range(6):
                an = k * math.pi / 3
                x0, y0 = c + S * 0.12 * math.cos(an), c + S * 0.12 * math.sin(an)
                x1, y1 = c + S * 0.3 * math.cos(an), c + S * 0.3 * math.sin(an)
                d.line([(x0, y0), (x1, y1)], fill=(80, 240, 255, 255), width=S // 40)
                d.ellipse([x1 - S * 0.035, y1 - S * 0.035, x1 + S * 0.035, y1 + S * 0.035], fill=(80, 240, 255, 255))
            d.rectangle([c - S * 0.08, c - S * 0.08, c + S * 0.08, c + S * 0.08], fill=col + (255,))
    im = glow_layer((S, S), dr, S // 30)
    return im.resize((sz, sz), Image.LANCZOS)

def radar_panel(sz, col, kind):
    im = Image.new('RGBA', (sz, sz), (6, 8, 14, 255)); d = ImageDraw.Draw(im)
    for k in range(0, sz, 18): d.line([(k, 0), (k, sz)], fill=(28, 34, 52, 255)); d.line([(0, k), (sz, k)], fill=(28, 34, 52, 255))
    b = badge(int(sz * 0.62), col, kind); im.alpha_composite(b, ((sz - b.width) // 2, (sz - b.height) // 2))
    return im

def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def logo(sz):
    S = sz * 2
    def dr(d):
        d.rounded_rectangle([S * 0.08, S * 0.08, S * 0.92, S * 0.92], radius=S // 10, fill=(10, 10, 18, 255), outline=(255, 47, 208, 255), width=S // 40)
        d.rounded_rectangle([S * 0.14, S * 0.14, S * 0.86, S * 0.86], radius=S // 14, outline=(46, 123, 255, 255), width=S // 60)
        f = font(int(S * 0.36)); d.text((S / 2, S * 0.44), 'NP', font=f, fill=(255, 190, 60, 255), anchor='mm')
        f2 = font(int(S * 0.075)); d.text((S / 2, S * 0.72), 'NEON PRECINCT', font=f2, fill=(80, 240, 255, 255), anchor='mm')
    im = glow_layer((S, S), dr, S // 40)
    return im.resize((sz, sz), Image.LANCZOS)

def run():
    for fn in sorted(os.listdir(UI)):
        if not fn.endswith('.png'): continue
        p = os.path.join(UI, fn); im = Image.open(p)
        out = recolor(im)
        scale = 3 if '-3x' in fn else (2 if '-2x' in fn else 1)
        if fn.startswith('sidebar'):
            out.paste(radar_panel(222 * scale, (46, 123, 255), 'police'), (290 * scale, 67 * scale))
            out.paste(radar_panel(222 * scale, (255, 47, 208), 'hackers'), (290 * scale, 290 * scale))
        if fn.startswith('loadscreen'):
            box = Image.new('RGBA', (256 * scale, 256 * scale), (0, 0, 0, 0)); box.alpha_composite(logo(256 * scale))
            out.paste(box, (0, 0))
        if fn.startswith('glyphs'):
            d = ImageDraw.Draw(out)
            for (y, c1, c2) in ((177, (46, 123, 255), (255, 190, 60)), (193, (255, 47, 208), (80, 240, 255))):
                x0, y0 = 226 * scale, y * scale
                d.rectangle([x0, y0, x0 + 30 * scale - 1, y0 + 15 * scale - 1], fill=(14, 16, 24, 255))
                d.rectangle([x0, y0 + 6 * scale, x0 + 30 * scale - 1, y0 + 9 * scale - 1], fill=c1 + (255,))
                d.rectangle([x0 + 12 * scale, y0 + 3 * scale, x0 + 18 * scale - 1, y0 + 12 * scale - 1], fill=c2 + (255,))
        out.save(p, optimize=True)
        print('restyled', fn)
run()
for nm, sz in (('icon.png', 32), ('icon-2x.png', 64), ('icon-3x.png', 96)):
    logo(sz).save(os.path.join(os.path.dirname(UI), nm))
