#!/usr/bin/env python3
"""Pack the engine data the browser build needs (mods/common, mods/neonprecinct, glsl, VERSION, AUTHORS)
into one blob + JSON index that main.js unpacks into the Emscripten MEMFS at /openra before the engine starts."""
import os, sys, json
src = sys.argv[1]; out = sys.argv[2]
roots = ['mods/common', 'mods/neonprecinct', 'glsl']
files = [f for f in ('VERSION', 'AUTHORS') if os.path.exists(os.path.join(src, f))]
for r in roots:
    for d, _, fs in os.walk(os.path.join(src, r)):
        for f in fs:
            files.append(os.path.relpath(os.path.join(d, f), src))
files.sort()
idx = []; off = 0
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, 'np-data.bin'), 'wb') as b:
    for f in files:
        data = open(os.path.join(src, f), 'rb').read()
        b.write(data); idx.append([f.replace(os.sep, '/'), off, len(data)]); off += len(data)
json.dump(idx, open(os.path.join(out, 'np-data.json'), 'w'))
print(len(files), 'files', off, 'bytes')
