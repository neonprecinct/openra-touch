# 0.2.1: rebuild only the CITY tile sheets from fresh art/tmp/tiles renders (maps and tileset yaml untouched).
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import tiles_iso as T
from pngmeta import save_sheet
T.build_templates()
for (tid, name, frames, terrain, cat, pick) in T.TEMPLATES:
    save_sheet(frames, os.path.join(T.BITS, name + '.png'), cols=len(frames))
print('tiles', len(T.TEMPLATES))
