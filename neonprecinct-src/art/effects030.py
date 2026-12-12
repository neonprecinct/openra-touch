#!/usr/bin/env python3
"""0.3.0 effects: noise-driven fireballs with sparks/debris, billowing smoke, flickering flames (original procedural art).
Keeps the frame counts of the 0.2.x sheets (sequences unchanged); frames are bigger to match the 1.4x units."""
import os, sys, math, random
import numpy as np
from PIL import Image
sys.path.insert(0, '/workspace/cyber-rts/gen')
from pngmeta import save_sheet
from spec import OUT
BITS = os.path.join(OUT, 'bits')

def fbm(h, w, seed, base=4, octaves=4, wrap_y=False):
    r = np.random.RandomState(seed); acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gh, gw = base * 2 ** o, base * 2 ** o
        g = r.rand(gh, gw).astype(np.float32)
        if wrap_y: g = np.vstack([g, g, g])
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h * (3 if wrap_y else 1)), Image.BICUBIC)
        a = np.asarray(im).astype(np.float32) / 255
        if wrap_y: a = a[h:2 * h]
        acc += a * amp; tot += amp; amp *= 0.5
    return acc / tot

STOPS = np.array([0.0, 0.18, 0.35, 0.55, 0.78, 1.0])
COLS = np.array([[38, 34, 38], [90, 34, 18], [200, 70, 16], [255, 140, 40], [255, 210, 120], [255, 250, 230]], np.float32)
def heat_rgb(h):
    return np.stack([np.interp(h, STOPS, COLS[:, c]) for c in range(3)], -1)

def toimg(rgb, a):
    out = np.zeros(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255); out[..., 3] = np.clip(a * 255, 0, 255)
    return Image.fromarray(out, 'RGBA')

def explosion(sz, n, seed, debris=True):
    r = random.Random(seed)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    N1 = fbm(sz, sz, seed, 3, 5); N2 = fbm(sz, sz, seed + 9, 5, 4)
    sparks = [(r.uniform(0, 2 * math.pi), r.uniform(0.25, 0.5), r.uniform(-0.3, 0.1)) for _ in range(10)]
    chunks = [(r.uniform(-1, 1), r.uniform(0.3, 1.0), r.uniform(0.6, 1.2)) for _ in range(7)]
    blobs = [(0, 0, 0.75)] + [(r.uniform(-0.45, 0.45), r.uniform(-0.4, 0.25), r.uniform(0.4, 0.62)) for _ in range(5)]
    frames = []
    for f in range(n):
        t = f / (n - 1)
        R = sz * (0.16 + 0.30 * (1 - (1 - min(1, t * 1.6)) ** 2.0))
        cx, cy = sz / 2, sz * 0.58 - t * sz * 0.12
        d = np.full((sz, sz), 9.0, np.float32)
        for (ox, oy, rs) in blobs:
            d = np.minimum(d, np.sqrt((xx - cx - ox * R) ** 2 + ((yy - cy - oy * R) * 1.15) ** 2) / (R * rs))
        noise = N1 * 0.65 + np.roll(N2, int(-t * sz * 0.3), 0) * 0.35
        dens = np.clip(1.2 - d - (noise - 0.5) * 1.5, 0, 1)
        dens = np.clip(dens * 2.2, 0, 1)
        temp = np.clip((1 - d * 0.8) * 1.35 * (1 - t) ** 1.25 + (noise - 0.5) * 0.4, 0, 1) * dens
        rgb = heat_rgb(temp)
        # smoke darkens late frames and lightens on top (moonlight)
        top = np.clip((cy - yy) / max(R, 1), 0, 1)
        smoke = np.array([44, 42, 48], np.float32) + top[..., None] * 25
        k = np.clip((t - 0.35) / 0.65, 0, 1)
        rgb = rgb * (1 - k * (1 - temp[..., None])) + smoke * (k * (1 - temp[..., None]))
        a = dens * (1 - t ** 2.5 * 0.85)
        a = np.maximum(a, temp)
        # sparks + debris
        if debris and t < 0.75:
            for (ang, sp, vz) in sparks:
                px = cx + math.cos(ang) * sp * sz * t * 1.1; py = cy + math.sin(ang) * sp * sz * t * 0.6 + vz * sz * t
                rr = max(0.8, sz / 48)
                m = np.clip(1 - np.sqrt((xx - px) ** 2 + (yy - py) ** 2) / rr, 0, 1) * (1 - t)
                rgb = rgb * (1 - m[..., None]) + np.array([255, 220, 150]) * m[..., None]; a = np.maximum(a, m)
            for (vx, vy, s) in chunks:
                px = cx + vx * sz * 0.42 * t; py = cy - vy * sz * 0.5 * t + sz * 0.9 * t * t
                if 0 <= px < sz and 0 <= py < sz and t > 0.12 and math.hypot(px - cx, (py - cy) * 1.15) > R * 0.85:
                    rr = s * max(1.0, sz / 40)
                    m = (np.abs(xx - px) < rr) & (np.abs(yy - py) < rr * 0.7)
                    rgb[m] = (25, 22, 20); a[m] = 1.0
        frames.append(toimg(rgb, a))
    return frames

def smoke(sz, n, seed, col=(96, 96, 110)):
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    N = fbm(sz, sz, seed, 3, 4); fr = []
    for f in range(n):
        t = f / (n - 1)
        cx, cy = sz / 2, sz * (0.7 - 0.35 * t); R = sz * (0.22 + 0.24 * t)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
        nn = np.roll(N, int(t * sz * 0.4), 0)
        dens = np.clip((1.1 - d) * 1.6 - (nn - 0.5) * 1.4, 0, 1)
        top = np.clip((cy - yy) / R, -1, 1)
        rgb = np.array(col, np.float32) * (0.85 + 0.35 * top[..., None])
        rgb = rgb + np.array([30, 10, 0], np.float32) * np.clip(-top, 0, 1)[..., None] * (1 - t)   # warm underside glow
        fr.append(toimg(rgb, dens * 0.85 * (1 - t ** 1.6)))
    return fr

def fire(n=8, w=32, h=44):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    N = fbm(h, w, 77, 3, 4, wrap_y=True); N2 = fbm(h, w, 78, 6, 3, wrap_y=True); fr = []
    for f in range(n):
        s = int(f * h / n)
        nn = np.roll(N, s, 0) * 0.65 + np.roll(N2, 2 * s % h, 0) * 0.35
        u = (xx - w / 2) / (w * 0.42); v = (h - 3 - yy) / (h * 0.9)    # v: 0 bottom .. 1 top
        shape = np.zeros_like(u)
        for k, (ou, hh, ww) in enumerate(((-0.42, 0.55, 0.38), (0.0, 0.95, 0.5), (0.4, 0.7, 0.36), (-0.15, 0.75, 0.3))):
            hk = hh * (0.8 + 0.25 * math.sin(f / n * 2 * math.pi * (1 + k % 2) + k * 1.7))
            vv = v / hk; width = np.clip(1 - vv, 0, 1) ** 0.65 * ww
            shape = np.maximum(shape, np.clip(1 - np.abs(u - ou - (nn - 0.5) * 0.25 * vv) / np.maximum(width, 1e-3), 0, 1) * (vv > -0.05))
        dens = np.clip(shape * 1.6 - (nn - 0.45) * 1.3 - v * 0.5, 0, 1)
        temp = np.clip(dens * (1.15 - v * 0.9), 0, 1)
        rgb = heat_rgb(0.25 + temp * 0.75)
        a = np.clip(dens * 1.3, 0, 1)
        # glow halo at the base
        g = np.clip(1 - np.sqrt(u ** 2 + ((v - 0.05) * 2.2) ** 2), 0, 1) ** 2 * 0.5
        rgb = rgb * (1 - g[..., None] * (1 - a[..., None])) + np.array([255, 120, 30]) * g[..., None] * (1 - a[..., None])
        a = np.maximum(a, g)
        fr.append(toimg(rgb, a))
    return fr

if __name__ == '__main__':
    S = lambda fr, name: save_sheet(fr, os.path.join(BITS, name))
    S(explosion(44, 8, 1), 'expl_s.png'); S(explosion(68, 10, 2), 'expl_m.png'); S(explosion(112, 12, 3), 'expl_l.png')
    S(smoke(44, 10, 4), 'smoke.png'); S(smoke(24, 6, 5, (92, 92, 104)), 'smoke_s.png'); S(fire(), 'fire.png')
    print('effects030 done')
