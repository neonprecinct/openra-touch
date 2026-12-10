# 0.2.1 vision fix part 2: RA-style "ring only" RevealsShroud (MinRange + RevealGeneratedShroud False) was copied
# without RA's inner RevealsShroud@GAPGEN partner, so every building left an unrevealed hole around itself.
# Neon Precinct has no gap generators, so reveal full discs: drop MinRange / RevealGeneratedShroud from RevealsShroud.
import re, sys, glob, os
MOD = sys.argv[1] if len(sys.argv) > 1 else '/workspace/openra-android/src/mods/neonprecinct'
n = 0
for f in glob.glob(os.path.join(MOD, 'rules', '*.yaml')):
    lines = open(f).read().split('\n'); out = []; inrs = False
    for ln in lines:
        if re.match(r'^\t-?RevealsShroud', ln): inrs = True; out.append(ln); continue
        if inrs and not ln.startswith('\t\t'): inrs = False
        if inrs and re.match(r'^\t\t(MinRange|RevealGeneratedShroud):', ln): n += 1; continue
        out.append(ln)
    open(f, 'w').write('\n'.join(out))
print('removed', n, 'ring-only keys')
