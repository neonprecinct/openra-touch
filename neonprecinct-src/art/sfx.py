# Original procedural sound effects for Neon Precinct (numpy synthesis, released CC0 by the author).
import numpy as np, wave, os, sys
OUT = '/workspace/openra-android/src/mods/neonprecinct/audio/sfx'
os.makedirs(OUT, exist_ok=True)
SR = 22050
rng = np.random.default_rng(1337)
def t(d): return np.arange(int(SR*d))/SR
def env(n, a=0.005, r=None):
    e = np.ones(n); na = max(1, int(a*SR)); e[:na] = np.linspace(0, 1, na)
    if r is None: r = n/SR
    nr = min(n, int(r*SR)); e[-nr:] *= np.exp(-np.linspace(0, 6, nr))
    return e
def tone(f, d, wav='sin', a=0.005, r=None):
    x = t(d); ph = 2*np.pi*np.cumsum(np.broadcast_to(f, x.shape) if np.ndim(f) else np.full(x.shape, f))/SR
    s = np.sin(ph) if wav=='sin' else (np.sign(np.sin(ph))*0.6 if wav=='sq' else (2*((ph/(2*np.pi))%1)-1)*0.7)
    return s*env(len(x), a, r)
def noise(d, r=None, lp=0.3):
    n = rng.standard_normal(int(SR*d))
    y = np.zeros_like(n); acc = 0
    for i in range(len(n)): acc += lp*(n[i]-acc); y[i] = acc
    return y/ (np.abs(y).max()+1e-9) * env(len(n), 0.002, r)
def cat(*xs, gap=0.0):
    out = []
    for x in xs: out += [x, np.zeros(int(gap*SR))]
    return np.concatenate(out)
def mix(*xs):
    n = max(len(x) for x in xs); o = np.zeros(n)
    for x in xs: o[:len(x)] += x
    return o
def save(name, x, vol=0.8):
    x = x/ (np.abs(x).max()+1e-9) * vol
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x*32767).astype('<i2').tobytes())
def sweep(f0, f1, d, wav='sin', r=None): return tone(np.linspace(f0, f1, int(SR*d)), d, wav, r=r)
def chime(notes, d=0.12, wav='sin', gap=0.02):
    return cat(*[mix(tone(f, d, wav, r=d), 0.3*tone(f*2, d, 'sin', r=d*0.6)) for f in notes], gap=gap)
def squelch(): return 0.5*noise(0.06, 0.06, 0.8)
def crunch(d): return np.round(noise(d, d, 0.5)*6)/6

# weapons
save('mg.wav', cat(*[mix(noise(0.035, 0.03, 0.6), 0.5*tone(180, 0.035, 'sq')) for _ in range(4)], gap=0.025), 0.6)
save('rocket.wav', mix(sweep(900, 300, 0.45, 'saw', 0.45)*0.4, noise(0.5, 0.5, 0.15)), 0.7)
save('cannon.wav', mix(noise(0.35, 0.3, 0.12), sweep(140, 50, 0.3, r=0.3)), 0.85)
save('cannon_heavy.wav', mix(noise(0.6, 0.5, 0.08), sweep(110, 35, 0.5, r=0.5), 0.3*sweep(2400, 600, 0.08, 'sq')), 0.9)
save('expl_small.wav', mix(noise(0.5, 0.45, 0.1), 0.5*sweep(90, 40, 0.4, r=0.4)), 0.8)
save('expl_large.wav', mix(noise(1.2, 1.1, 0.06), sweep(70, 25, 1.0, r=1.0), 0.3*crunch(0.4)), 0.95)
save('expl_building.wav', mix(noise(1.6, 1.5, 0.05), sweep(60, 20, 1.4, r=1.4), 0.25*cat(np.zeros(int(0.3*SR)), noise(0.8, 0.8, 0.4))), 0.95)
save('orbital_impact.wav', mix(sweep(3000, 80, 0.4, 'saw', 0.4)*0.4, cat(np.zeros(int(0.35*SR)), noise(2.2, 2.0, 0.04)), cat(np.zeros(int(0.35*SR)), sweep(55, 18, 2.0, r=2.0))), 0.95)
save('orbital_lock.wav', cat(*[tone(1760, 0.06, 'sq') for _ in range(6)], gap=0.08), 0.6)
save('blackout_impact.wav', mix(noise(2.0, 1.8, 0.05), crunch(1.2)*0.5, sweep(60, 20, 1.8, r=1.8), 0.4*tone(60, 1.5, 'saw', r=1.5)), 0.95)
save('blackout_warn.wav', cat(*[mix(crunch(0.08)*0.6, tone(120, 0.08, 'saw')) for _ in range(5)], gap=0.05), 0.6)
# misc
save('squish.wav', mix(noise(0.18, 0.15, 0.2), sweep(300, 80, 0.15, r=0.15)), 0.6)
save('place.wav', mix(noise(0.25, 0.2, 0.15), tone(90, 0.25, r=0.25), 0.4*tone(1200, 0.05, 'sq')), 0.7)
save('cash.wav', chime([1318, 1760], 0.07, 'sq', 0.01), 0.5)
save('cashtick.wav', tone(2093, 0.03, 'sq', r=0.03), 0.35)
save('die1.wav', mix(sweep(520, 160, 0.35, 'saw', 0.35), 0.4*noise(0.3, 0.3, 0.3)), 0.6)
save('die2.wav', mix(sweep(380, 110, 0.45, 'sq', 0.45), 0.3*noise(0.4, 0.4, 0.3)), 0.6)
# voices: police = radio squelch + two-tone chirp, hackers = glitchy digital blips
save('p_select1.wav', cat(squelch(), chime([660, 880], 0.07, 'sq', 0.0), squelch()), 0.6)
save('p_select2.wav', cat(squelch(), chime([880, 660], 0.07, 'sq', 0.0), squelch()), 0.6)
save('p_ack1.wav', cat(squelch(), chime([660, 990], 0.06, 'sq', 0.01), squelch()), 0.6)
save('p_ack2.wav', cat(squelch(), chime([990, 1320], 0.05, 'sq', 0.01), squelch()), 0.6)
def glitch(fs):
    return cat(*[mix(tone(f, 0.04, 'sq', r=0.04), 0.3*crunch(0.04)) for f in fs], gap=0.012)
save('h_select1.wav', glitch([1500, 700, 2200, 1100]), 0.55)
save('h_select2.wav', glitch([900, 1800, 600]), 0.55)
save('h_ack1.wav', glitch([2400, 1200]), 0.55)
save('h_ack2.wav', glitch([1600, 2600, 800]), 0.55)
save('e_select.wav', cat(tone(523, 0.05, 'sq'), tone(784, 0.05, 'sq'), tone(1046, 0.05, 'sq'), gap=0.01), 0.5)
save('e_ack.wav', cat(tone(1046, 0.05, 'sq'), tone(784, 0.07, 'sq'), gap=0.01), 0.5)
save('pv_select.wav', cat(mix(tone(90, 0.2, 'saw', r=0.2), 0.3*noise(0.2, 0.2, 0.2)), chime([740], 0.08, 'sq')), 0.6)
save('pv_ack.wav', cat(mix(tone(110, 0.15, 'saw', r=0.15), 0.3*noise(0.15, 0.15, 0.2)), chime([988], 0.06, 'sq')), 0.6)
save('hv_select.wav', cat(sweep(200, 900, 0.15, 'saw'), glitch([1700])), 0.6)
save('hv_ack.wav', cat(sweep(900, 300, 0.12, 'saw'), glitch([2100])), 0.6)
# notifications: original UI chimes (EVA-style cues without speech)
N = {'n_attack': [880, 659, 880, 659], 'n_building': [523, 659], 'n_cancel': [659, 440], 'n_complete': [523, 659, 784],
     'n_funds': [440, 415, 392], 'n_generic': [784], 'n_levelup': [784, 988, 1175, 1568], 'n_lose': [392, 349, 311, 262],
     'n_lost': [523, 392], 'n_lowpower': [330, 330, 262], 'n_newoptions': [659, 784, 988], 'n_power': [262, 392],
     'n_radar': [988, 1319], 'n_ready': [784, 1047], 'n_repair': [587, 698], 'n_select': [1047], 'n_unitready': [659, 880],
     'n_win': [523, 659, 784, 1047]}
for k, v in N.items(): save(k + '.wav', chime(v, 0.13, 'sin', 0.03), 0.55)
save('warn_orbital.wav', cat(*[sweep(600, 1400, 0.35, 'sq', 0.35) for _ in range(3)], gap=0.1), 0.6)
save('warn_blackout.wav', cat(*[mix(tone(70, 0.3, 'saw', r=0.3), crunch(0.3)*0.5) for _ in range(3)], gap=0.12), 0.6)
print('sfx', len(os.listdir(OUT)))
