import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import blib as B
sc = B.reset(); B.camera(64, 64)
M = B.std_mats()
m = B.Model()
# quick tank
m.box((0,0,0.18),(0.62,0.95,0.22),M['body'])
m.box((0,0,0.32),(0.5,0.7,0.08),M['team'])
for x in (-0.33,0.33): m.box((x,0,0.12),(0.14,1.0,0.22),M['tire'])
m.box((0,0.55,0.12),(0.7,0.08,0.18),M['steel'],rot=(25,0,0))
t = m.empty((0,-0.05,0.36))
m.box((0,-0.05,0.44),(0.36,0.42,0.14),M['body'],parent=None).parent=m.root
m.cyl((0,0.35,0.45),0.035,0.5,M['steel'],axis='y')
m.box((0.12,-0.2,0.53),(0.1,0.06,0.04),M['red']); m.box((-0.12,-0.2,0.53),(0.1,0.06,0.04),M['blue'])
for i,a in enumerate([0,45,90]):
    m.root.rotation_euler=(0,0,math.radians(a))
    B.render_to('/workspace/cyber-rts/art/tmp/t%d.png'%i)
