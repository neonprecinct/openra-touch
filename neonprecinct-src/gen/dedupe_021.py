#!/usr/bin/env python3
"""Drop the earlier copy of any trait key repeated inside one actor block (RA leftovers such as a second
SpawnActorsOnSell). Harmless until another file adds to the same actor, then MiniYaml.Merge rejects it."""
import re, glob, os, sys
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
for f in sorted(glob.glob(os.path.join(MOD, 'rules', '*.yaml'))):
    lines = open(f).read().split('\n'); out = []; i = 0; fixed = []
    while i < len(lines):
        if lines[i] and not lines[i].startswith(('\t', '#')):
            j = i + 1
            while j < len(lines) and (lines[j].startswith('\t') or lines[j] == '' and j + 1 < len(lines) and lines[j + 1].startswith('\t')):
                j += 1
            body = lines[i + 1:j]; traits = []
            for k, ln in enumerate(body):
                m = re.match(r'^\t([^\t\s][^:]*):', ln)
                if m: traits.append((m.group(1), k))
            seen = {}
            for name, k in traits: seen.setdefault(name, []).append(k)
            drop = set()
            for name, ks in seen.items():
                if len(ks) > 1:
                    for k in ks[:-1]:
                        e = k + 1
                        while e < len(body) and body[e].startswith('\t\t'): e += 1
                        drop.update(range(k, e)); fixed.append(lines[i] + name)
            out.append(lines[i]); out += [b for k, b in enumerate(body) if k not in drop]; i = j
        else:
            out.append(lines[i]); i += 1
    if fixed:
        open(f, 'w').write('\n'.join(out)); print(os.path.basename(f), fixed)
