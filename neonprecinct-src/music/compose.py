#!/usr/bin/env python3
"""Neon Precinct soundtrack: fully procedural synthwave/darksynth, composed and synthesized in code.
No samples, no SoundFonts: every sound is generated from oscillators and noise here. CC0.
usage: compose.py <track-id> <out.wav>"""
import sys, numpy as np, scipy.signal as ss, wave

SR = 44100
F = np.float32

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12.0)

def lp(x, fc, order=2):
    fc = min(max(fc, 30), SR * 0.45)
    return ss.sosfilt(ss.butter(order, fc / (SR / 2), output='sos'), x).astype(F)

def hp(x, fc, order=2):
    return ss.sosfilt(ss.butter(order, fc / (SR / 2), 'highpass', output='sos'), x).astype(F)

def bp(x, lo, hi):
    return ss.sosfilt(ss.butter(2, [lo / (SR / 2), hi / (SR / 2)], 'bandpass', output='sos'), x).astype(F)

def saw(f, n, ph=0.0):
    t = np.arange(n, dtype=np.float64) / SR
    return (2 * ((f * t + ph) % 1.0) - 1).astype(F)

def sq(f, n, pw=0.5):
    t = np.arange(n, dtype=np.float64) / SR
    return np.where((f * t) % 1.0 < pw, 1.0, -1.0).astype(F)

def sine(f, n):
    return np.sin(2 * np.pi * f * np.arange(n) / SR).astype(F)

def expdec(n, tau):
    return np.exp(-np.arange(n) / (tau * SR)).astype(F)

def ar(n, a, r):
    e = np.ones(n, F)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

class Bus:
    def __init__(self, n):
        self.L = np.zeros(n, F); self.R = np.zeros(n, F)
    def add(self, x, at, pan=0.0, g=1.0):
        at = int(at)
        if at >= len(self.L): return
        x = x[:len(self.L) - at] * g
        self.L[at:at + len(x)] += x * np.sqrt((1 - pan) / 2)
        self.R[at:at + len(x)] += x * np.sqrt((1 + pan) / 2)

# ---------------------------------------------------------------- instruments
def kick(punch=1.0):
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 42 + 110 * np.exp(-t / 0.035) * punch
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.16)
    x[:200] += np.random.default_rng(1).normal(0, 0.4, 200) * np.linspace(1, 0, 200)
    return np.tanh(1.6 * x).astype(F)

def snare(rng, big=False):
    n = int((0.6 if big else 0.25) * SR)
    nz = bp(rng.normal(0, 1, n).astype(F), 900, 7000) * expdec(n, 0.12 if big else 0.07)
    tone = sine(185, n) * expdec(n, 0.05)
    return (0.9 * nz + 0.6 * tone).astype(F)

def hat(rng, open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    return (hp(rng.normal(0, 1, n).astype(F), 7000) * expdec(n, 0.07 if open_ else 0.012)).astype(F)

def metal(rng, f0=320):
    n = int(0.5 * SR)
    x = sum(sq(f0 * r, n) for r in (1.0, 1.47, 2.09, 2.76, 3.42)) / 5
    return (bp(x, 600, 6000) * expdec(n, 0.09)).astype(F)

def riser(rng, n):
    x = rng.normal(0, 1, n).astype(F)
    out = np.zeros(n, F); seg = n // 16
    for i in range(16):
        out[i * seg:(i + 1) * seg] = hp(x[i * seg:(i + 1) * seg], 300 + 500 * i)
    return out * np.linspace(0, 1, n, dtype=F) ** 2

def bassnote(m, dur, cut, rng):
    n = int(dur * SR); f = mtof(m)
    x = saw(f, n) + 0.6 * saw(f * 1.005, n, 0.3) + 0.5 * sq(f / 2, n)
    e = expdec(n, 0.18)
    x = lp(x * 0.5, cut * (0.4 + 0.6 * float(e[0])), 4)
    return (x * ar(n, 0.003, 0.02) * (0.4 + 0.6 * e)).astype(F)

def padnote(m, dur, cut):
    n = int((dur + 1.2) * SR); f = mtof(m)
    x = sum(saw(f * d, n, ph) for d, ph in ((1.0, 0), (1.006, 0.33), (0.994, 0.66)))
    x = lp(x / 3, cut, 2)
    return (x * ar(n, min(0.6, dur / 2), 1.2)).astype(F)

def pluck(m, dur, cut, wave='saw'):
    n = int(dur * SR); f = mtof(m)
    x = saw(f, n) if wave == 'saw' else sq(f, n, 0.3)
    x = lp(x, cut, 2)
    return (x * expdec(n, 0.09) * ar(n, 0.002, 0.01)).astype(F)

def leadnote(m, dur, cut):
    n = int(dur * SR); t = np.arange(n) / SR
    f = mtof(m) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) * 4, 0, 1))
    ph = np.cumsum(f) / SR
    x = (2 * (ph % 1) - 1) + 0.7 * (2 * ((ph * 1.004 + 0.5) % 1) - 1)
    x = lp(x.astype(F) * 0.5, cut, 2)
    return (x * ar(n, 0.01, 0.08)).astype(F)

# ---------------------------------------------------------------- tracks
MINOR = [0, 2, 3, 5, 7, 8, 10]
PHRYG = [0, 1, 3, 5, 7, 8, 10]
HARM = [0, 2, 3, 5, 7, 8, 11]

TRACKS = {
  # id: bpm, root midi, scale, progression (scale degrees), sections [(bars, layers)], seed
  'np-menu': dict(bpm=84, root=45, scale=MINOR, prog=[0, 5, 3, 4], seed=11, sections=[
      (4, 'pad'), (8, 'pad arp'), (8, 'pad arp bass lead'), (8, 'pad arp bass hats lead'), (8, 'pad arp bass'), (4, 'pad')]),
  'np-precinct13': dict(bpm=118, root=40, scale=MINOR, prog=[0, 5, 2, 6], seed=21, sections=[
      (8, 'pad arp'), (8, 'pad arp hats bass'), (16, 'kick snare hats bass arp pad'), (16, 'kick snare hats bass arp pad lead'),
      (8, 'pad arp riserend'), (16, 'kick snare hats bass arp pad lead metal'), (16, 'kick snare hats bass pad lead'), (8, 'pad arp')]),
  'np-neonrain': dict(bpm=100, root=42, scale=MINOR, prog=[0, 3, 5, 4], seed=33, sections=[
      (8, 'pad'), (8, 'pad arp'), (16, 'kick snare hats bass pad arp'), (16, 'kick snare hats bass pad arp lead'),
      (8, 'pad lead'), (16, 'kick snare hats bass pad arp lead'), (8, 'pad arp')]),
  'np-blackout': dict(bpm=126, root=38, scale=PHRYG, prog=[0, 1, 0, 6], seed=45, sections=[
      (8, 'bass metal'), (8, 'kick bass metal hats'), (16, 'kick snare hats bass metal arp'), (16, 'kick snare hats bass metal arp lead pad'),
      (8, 'pad metal riserend'), (16, 'kick snare hats bass metal arp lead'), (16, 'kick snare hats bass metal pad'), (8, 'bass metal')]),
  'np-orbital': dict(bpm=110, root=41, scale=HARM, prog=[0, 5, 3, 4], seed=57, sections=[
      (8, 'pad arp'), (16, 'kick hats bass pad arp'), (16, 'kick snare hats bass pad arp lead'), (8, 'pad lead riserend'),
      (16, 'kick snare hats bass pad arp lead metal'), (16, 'kick snare hats bass pad arp'), (8, 'pad')]),
  'np-dataheist': dict(bpm=122, root=43, scale=MINOR, prog=[0, 6, 5, 6], seed=69, sections=[
      (8, 'arp hats'), (8, 'arp hats bass kick'), (16, 'kick snare hats bass arp pad'), (16, 'kick snare hats bass arp pad lead'),
      (8, 'pad arp riserend'), (16, 'kick snare hats bass arp lead metal'), (16, 'kick snare hats bass arp pad lead'), (8, 'arp pad')]),
}

def chord(scale, root, deg, octave=0):
    out = []
    for k in (0, 2, 4):
        d = deg + k
        out.append(root + scale[d % 7] + 12 * (d // 7) + 12 * octave)
    return out

def make_motif(rng, scale, root, bars=2):
    # list of (beat offset, length beats, midi)
    notes = []; b = 0.0
    lens = [0.5, 0.5, 1.0, 1.0, 1.5, 0.5, 2.0]
    deg = rng.integers(0, 5)
    while b < bars * 4:
        L = float(rng.choice(lens))
        L = min(L, bars * 4 - b)
        if rng.random() < 0.15 and b > 0:
            b += L; continue
        deg = int(np.clip(deg + rng.choice([-2, -1, -1, 0, 1, 1, 2, 3]), -2, 9))
        notes.append((b, L, root + 24 + scale[deg % 7] + 12 * (deg // 7)))
        b += L
    return notes

def render(tid):
    T = TRACKS[tid]; rng = np.random.default_rng(T['seed'])
    bpm, root, scale, prog = T['bpm'], T['root'], T['scale'], T['prog']
    beat = 60.0 / bpm; bar = 4 * beat
    total_bars = sum(s[0] for s in T['sections'])
    n = int((total_bars * bar + 4) * SR)
    dry, wet, duckd = Bus(n), Bus(n), Bus(n)
    kicks = []
    K = kick(); motif = make_motif(rng, scale, root); motif2 = make_motif(rng, scale, root)
    S = lambda t: int(t * SR)
    barno = 0
    for si, (nb, layers) in enumerate(T['sections']):
        L = set(layers.split())
        energy = 0.5 + 0.5 * min(1, len(L) / 7)
        for b in range(nb):
            t0 = (barno + b) * bar
            deg = prog[(barno + b) % len(prog)]
            ch = chord(scale, root, deg, 1)
            cut = 900 + 2200 * (b / max(1, nb - 1)) if 'kick' not in L else 3200
            if 'pad' in L:
                for i, m in enumerate(ch + [ch[0] + 12]):
                    p = padnote(m + 12, bar, 1800 if 'kick' in L else 1200)
                    duckd.add(p, S(t0), pan=(-0.6, 0.6, -0.2, 0.3)[i], g=0.10)
                    wet.add(p, S(t0), pan=(-0.6, 0.6, -0.2, 0.3)[i], g=0.05)
            if 'bass' in L:
                broot = root + scale[deg % 7] - (12 if scale[deg % 7] > 7 else 0)
                pat = [(i * 0.5, 0.45) for i in range(8)] if bpm < 115 else [(i * 0.25, 0.22) for i in range(16) if i % 4 != 0 or True]
                for k, (bt, ln) in enumerate(pat):
                    m = broot + (12 if (k % 4 == 3 and bpm >= 115) else 0)
                    duckd.add(bassnote(m, ln * beat, 500 + 900 * energy, rng), S(t0 + bt * beat), g=0.30)
            if 'arp' in L:
                seq = ch + [ch[0] + 12, ch[2], ch[1]]
                step = 0.25 if bpm < 110 else 0.5
                steps = int(4 / step)
                for i in range(steps):
                    m = seq[i % len(seq)] + 12
                    p = pluck(m, step * beat * 0.9, cut, 'saw' if si % 2 else 'sq')
                    pan = -0.4 if i % 2 else 0.4
                    dry.add(p, S(t0 + i * step * beat), pan=pan, g=0.07)
                    # ping-pong dotted-eighth delay
                    for k in range(1, 4):
                        dry.add(p, S(t0 + i * step * beat + k * 0.75 * beat), pan=-pan if k % 2 else pan, g=0.07 * 0.45 ** k)
            if 'kick' in L:
                for i in range(4):
                    if 'snare' not in L and i % 2 and b % 2 == 0:
                        continue
                    dry.add(K, S(t0 + i * beat), g=0.55); kicks.append(t0 + i * beat)
            if 'snare' in L:
                for i in (1, 3):
                    sn = snare(rng, big=(b % 4 == 3 and i == 3))
                    dry.add(sn, S(t0 + i * beat), g=0.28); wet.add(sn, S(t0 + i * beat), g=0.22)
                if b % 8 == 7:
                    for k in range(4):
                        dry.add(snare(rng), S(t0 + (3 + k * 0.25) * beat), g=0.12 + 0.04 * k)
            if 'hats' in L:
                for i in range(16 if bpm >= 115 else 8):
                    st = 0.25 if bpm >= 115 else 0.5
                    op = (i * st) % 1 == 0.5
                    dry.add(hat(rng, op), S(t0 + i * st * beat), pan=0.3 if i % 2 else -0.15, g=(0.045 if op else 0.03) * (1.2 if i % 4 == 2 else 1))
            if 'metal' in L and b % 2 == 1:
                mh = metal(rng, 280 + 40 * (b % 3))
                dry.add(mh, S(t0 + 3.5 * beat), pan=0.5, g=0.12); wet.add(mh, S(t0 + 3.5 * beat), g=0.12)
                if 'kick' not in L:
                    dry.add(metal(rng, 200), S(t0 + 1.5 * beat), pan=-0.5, g=0.1)
            if 'lead' in L:
                mt = motif if (b // 2) % 2 == 0 else motif2
                if b % 2 == 0:
                    for bt, ln, m in mt:
                        # follow the chord: transpose motif so it fits the bar's chord root shift
                        mm = m + (0 if (b // 4) % 2 == 0 else (12 if m < root + 30 else 0))
                        nl = leadnote(mm, ln * beat, 2600 + 1400 * energy)
                        dry.add(nl, S(t0 + bt * beat), pan=0.05, g=0.11)
                        wet.add(nl, S(t0 + bt * beat), g=0.09)
                        for k in range(1, 3):
                            wet.add(nl, S(t0 + bt * beat + k * beat), pan=(-0.5, 0.5)[k % 2], g=0.06 * 0.5 ** k)
            if 'riserend' in L and b == nb - 2:
                r_ = riser(rng, S(2 * bar))
                dry.add(r_, S(t0), g=0.10); wet.add(r_, S(t0), g=0.08)
        barno += nb
    # sidechain duck
    duck = np.ones(n, F)
    dn = int(0.25 * SR); shape = 1 - 0.55 * np.exp(-np.arange(dn) / (0.07 * SR)).astype(F)
    for kt in kicks:
        a = int(kt * SR); duck[a:a + dn] = np.minimum(duck[a:a + dn], shape[:max(0, min(dn, n - a))])
    # reverb: decaying stereo noise IR
    irn = int(2.4 * SR); rr = np.random.default_rng(7)
    irL = (rr.normal(0, 1, irn) * np.exp(-np.arange(irn) / (0.55 * SR))).astype(F)
    irR = (rr.normal(0, 1, irn) * np.exp(-np.arange(irn) / (0.55 * SR))).astype(F)
    irL, irR = lp(irL, 5000), lp(irR, 5000)
    irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
    wL = ss.oaconvolve(wet.L, irL)[:n].astype(F); wR = ss.oaconvolve(wet.R, irR)[:n].astype(F)
    L = dry.L + duckd.L * duck + 0.9 * wL
    R = dry.R + duckd.R * duck + 0.9 * wR
    L, R = hp(L, 28), hp(R, 28)
    # fade, glue, normalise
    fo = int(3 * SR); fade = np.ones(n, F); fade[-fo:] = np.linspace(1, 0, fo)
    L, R = L * fade, R * fade
    pk = max(np.abs(L).max(), np.abs(R).max())
    L, R = np.tanh(1.3 * L / pk) / np.tanh(1.3), np.tanh(1.3 * R / pk) / np.tanh(1.3)
    out = np.stack([L, R], 1) * 0.89
    return out, n / SR

if __name__ == '__main__':
    tid, path = sys.argv[1], sys.argv[2]
    out, dur = render(tid)
    pcm = (np.clip(out, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print(tid, round(dur, 1), 's', 'rms', float(np.sqrt((out ** 2).mean())))
