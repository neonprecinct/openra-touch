#!/usr/bin/env python3
"""0.2.1 post-processing for the generated Neon Precinct mod (idempotent, run after the 0.2.0 pipeline).
Part 1: vision. RA-borrowed RevealsShroud ranges are WDist; on RectangularIsometric a cell spans 1448 units,
so RA ranges reveal ~30% fewer cells and units outranged their own sight (enemies in range sat in fog)."""
import re, glob, os, sys
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
MARK = '# np021-vision'

def wd(s):
    m = re.match(r'^(-?\d+)c(\d+)$', s.strip())
    return int(m.group(1)) * 1024 + int(m.group(2)) if m else int(s)
def fmt(v): return '%dc%d' % (v // 1024, v % 1024)

def blocks(text):
    out = {}; cur = None
    for ln in text.split('\n'):
        m = re.match(r'^([^\s#][^:]*):', ln)
        if m: cur = m.group(1); out[cur] = []; continue
        if cur is not None: out[cur].append(ln)
    return out

rule_files = sorted(glob.glob(os.path.join(MOD, 'rules', '*.yaml')))
texts = {f: open(f).read() for f in rule_files}
if any(MARK in t for t in texts.values()):
    print('vision already patched'); sys.exit(0)
acts = {}
for t in texts.values(): acts.update(blocks(t))
wpn = blocks(open(os.path.join(MOD, 'weapons', 'weapons.yaml')).read())
def wrange(w, d=0):
    for ln in wpn.get(w, []):
        m = re.match(r'^\tRange:\s*(\S+)', ln)
        if m: return wd(m.group(1))
    for ln in wpn.get(w, []):
        m = re.match(r'^\tInherits:\s*(\S+)', ln)
        if m and d < 8: return wrange(m.group(1), d + 1)
    return 0

def own(a):
    """(vision range or None, removed?, [weapons], [parents])"""
    rng = None; ws = []; par = []; sec = None
    for ln in acts.get(a, []):
        m = re.match(r'^\t(-?)([^\s:@]+)(@[^\s:]+)?:\s*(.*)$', ln)
        if m:
            sec = (m.group(2), m.group(3) or '')
            if m.group(2) == 'Inherits': par.append(m.group(4).strip())
            continue
        m2 = re.match(r'^\t\tRange:\s*(\S+)', ln)
        if m2 and sec == ('RevealsShroud', ''): rng = wd(m2.group(1))
        m3 = re.match(r'^\t\tWeapon:\s*(\S+)', ln)
        if m3 and sec[0] == 'Armament': ws.append(m3.group(1))
    return rng, ws, par

def resolve(a, d=0):
    rng, ws, par = own(a)
    for p in par:
        if d > 10: break
        pr, pw = resolve(p, d + 1)
        if rng is None: rng = pr
        ws = ws + pw
    return rng, ws

SCALE = 1.5          # ~1448/1024 plus a little: iso cells are wider than WDist cells
MARGIN = 2 * 1024 + 512
# 1) scale every RevealsShroud Range/MinRange in place
for f, t in texts.items():
    out = []; sec = None
    for ln in t.split('\n'):
        m = re.match(r'^\t(-?)([^\s:@]+)(@[^\s:]+)?:', ln)
        if m: sec = m.group(2)
        elif re.match(r'^\S', ln): sec = None
        m2 = re.match(r'^(\t\t)(Range|MinRange):\s*(\S+)\s*$', ln)
        if m2 and sec == 'RevealsShroud':
            v = int(round(wd(m2.group(3)) * SCALE / 128.0)) * 128
            ln = '%s%s: %s' % (m2.group(1), m2.group(2), fmt(v))
        out.append(ln)
    texts[f] = '\n'.join(out)
acts = {}
for t in texts.values(): acts.update(blocks(t))
# 2) every armed actor sees at least its longest weapon + margin
report = []
for f, t in list(texts.items()):
    for a in list(blocks(t).keys()):
        if a.startswith('^'): continue
        rng, ws = resolve(a)
        if not ws: continue
        need = max(wrange(w) for w in ws) + MARGIN
        if rng is None or rng < need:
            lines = texts[f].split('\n')
            i = lines.index(a + ':')
            # find an existing own RevealsShroud block
            j = i + 1; found = None
            while j < len(lines) and (lines[j].startswith('\t') or lines[j] == ''):
                if lines[j] == '\tRevealsShroud:': found = j
                j += 1
            if found is not None:
                k = found + 1
                while k < len(lines) and lines[k].startswith('\t\t'):
                    if re.match(r'^\t\tRange:', lines[k]): lines[k] = '\t\tRange: ' + fmt(need)
                    k += 1
            else:
                lines[i + 1:i + 1] = ['\tRevealsShroud:', '\t\tRange: ' + fmt(need)]
            texts[f] = '\n'.join(lines)
            report.append('%s %s -> %s' % (a, fmt(rng) if rng else '-', fmt(need)))
for f, t in texts.items():
    if f.endswith('defaults.yaml'): t = MARK + '\n' + t
    open(f, 'w').write(t)
print('vision raised:', ', '.join(report))
