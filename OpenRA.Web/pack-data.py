#!/usr/bin/env python3
"""Pack the engine/mod data for the browser build into per-game blobs + JSON indexes.
main.js unpacks core + the chosen game's pack into the Emscripten MEMFS at /openra before the engine starts.

Only open-source files are packed: for ra/cnc/d2k and the *-content installer mods we take exactly the files
tracked in git (the OpenRA repository), so no original EA game content can ever end up in the web build.
Original content is downloaded at runtime by the in-game content installer into /support (IndexedDB)."""
import os, sys, json, subprocess
src = sys.argv[1]; out = sys.argv[2]

def tracked(path):
    r = subprocess.run(['git', 'ls-files', '-z', path], cwd=src, capture_output=True, check=True)
    return [f for f in r.stdout.decode().split('\0') if f]

def walk(path):
    res = []
    for d, _, fs in os.walk(os.path.join(src, path)):
        for f in fs:
            res.append(os.path.relpath(os.path.join(d, f), src).replace(os.sep, '/'))
    return res

packs = {
    'core': [f for f in ('VERSION', 'AUTHORS', 'global mix database.dat') if os.path.exists(os.path.join(src, f))] + walk('glsl') + walk('mods/common') + tracked('mods/common-content'),
    'neonprecinct': walk('mods/neonprecinct'),
    'ra': tracked('mods/ra') + tracked('mods/ra-content'),
    'cnc': tracked('mods/cnc') + tracked('mods/cnc-content'),
    'd2k': tracked('mods/d2k') + tracked('mods/d2k-content'),
}

os.makedirs(out, exist_ok=True)
summary = {}
for name, files in packs.items():
    files = sorted(set(files))
    idx = []; off = 0
    with open(os.path.join(out, name + '.bin'), 'wb') as b:
        for f in files:
            data = open(os.path.join(src, f), 'rb').read()
            b.write(data); idx.append([f, off, len(data)]); off += len(data)
    json.dump(idx, open(os.path.join(out, name + '.json'), 'w'))
    summary[name] = [len(files), off]
    print(name, len(files), 'files', off, 'bytes')
json.dump(summary, open(os.path.join(out, 'packs.json'), 'w'))
