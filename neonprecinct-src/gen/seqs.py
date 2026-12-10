import os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, '/workspace/cyber-rts/art')
from miniyaml import Node
import manifest as A

def seq(name, **kw):
    n = Node(name, kw.pop('_v', ''))
    for k, v in kw.items():
        n.children.append(Node(k, str(v)))
    return n

def unit_seqs():
    out = []
    for vid, (sz, tur) in A.VEHICLES.items():
        n = Node(vid, '', [Node('Defaults', '', [Node('Filename', vid + '.png')]), seq('idle', Facings=32)])
        if tur: n.children.append(seq('turret', Filename=vid + '-turret.png', Facings=32))
        n.children.append(seq('muzzle', Filename='muzzle.png', Length=3))
        n.children.append(seq('icon', Filename=vid + '-icon.png'))
        out.append(n)
        out.append(Node(vid + '.husk', '', [Node('Defaults', '', [Node('Filename', vid + '.husk.png')]), seq('idle', Facings=32)]))
    for aid, sz in A.AIRCRAFT.items():
        n = Node(aid, '', [Node('Defaults', '', [Node('Filename', aid + '.png')]), seq('idle', Facings=32),
             seq('muzzle', Filename='muzzle.png', Length=3), seq('icon', Filename=aid + '-icon.png')])
        out.append(n)
    F = A.INF_FRAMES
    for iid in A.INFANTRY:
        n = Node(iid, '', [Node('Defaults', '', [Node('Filename', iid + '.png')])])
        n.children.append(seq('stand', Facings=8))
        n.children.append(seq('run', Start=F['run'][0], Length=4, Facings=8, Tick=100))
        n.children.append(seq('shoot', Start=F['shoot'][0], Length=2, Facings=8, Tick=80))
        for i in range(1, 7):
            d = F['die1'] if i in (1, 2, 5) else F['die2']
            n.children.append(seq('die%d' % i, Start=d[0], Length=d[1], Tick=90))
        n.children.append(seq('die-crushed', Start=F['crushed'][0], Length=1, Tick=1600, ZOffset=-511))
        n.children.append(seq('icon', Filename=iid + '-icon.png'))
        out.append(n)
    for bid in A.BUILDINGS:
        ox, oy = A.seq_offset(bid)
        d = Node('Defaults', '', [Node('Filename', bid + '.png'), Node('Offset', '%d,%d' % (ox, oy))])
        n = Node(bid, '', [d, seq('idle'), seq('damaged-idle', Start=1), seq('make', Start=2, Length=A.MAKE_FRAMES, Tick=60)])
        if bid in A.DEF_TURRETS:
            n.children.append(seq('turret', Filename=bid + '-turret.png', Facings=32, Offset='0,0'))
            n.children.append(seq('muzzle', Filename='muzzle.png', Length=3, Offset='0,0'))
        n.children.append(seq('icon', Filename=bid + '-icon.png', Offset='0,0'))
        out.append(n)
    for cid in A.CITY:
        ox, oy = A.seq_offset(cid)
        out.append(Node(cid, '', [Node('Defaults', '', [Node('Filename', cid + '.png'), Node('Offset', '%d,%d' % (ox, oy))]), seq('idle'), seq('damaged-idle', Start=1)]))
    return out

# effect images: name -> {sequence: (file, start, length, extra)}
def fx(file, start=0, length=1, **kw):
    d = dict(Filename=file, Start=start, Length=length); d.update(kw); return d

EFFECTS = {
 'explosion': dict(
    piff=fx('piff.png', 0, 4, Tick=60), piffs=fx('piff.png', 0, 4, Tick=60), water_piff=fx('piff.png', 0, 4), water_piffs=fx('piff.png', 0, 4),
    small_explosion=fx('expl_s.png', 0, 8, Tick=50), med_explosion=fx('expl_m.png', 0, 10, Tick=50),
    flak_explosion_ground=fx('expl_s.png', 0, 8, Tick=50), small_explosion_air=fx('expl_s.png', 0, 8, Tick=50),
    med_explosion_air=fx('expl_m.png', 0, 10, Tick=50), large_splash=fx('expl_m.png', 0, 10), napalm=fx('expl_m.png', 0, 10),
    building_napalm=fx('expl_m.png', 0, 10), nuke=fx('expl_l.png', 0, 12, Tick=60), med_splash=fx('piff.png', 0, 4),
    self_destruct=fx('expl_m.png', 0, 10), artillery_explosion=fx('expl_m.png', 0, 10), building=fx('expl_l.png', 0, 12, Tick=55),
    small_splash=fx('piff.png', 0, 4), large_explosion=fx('expl_l.png', 0, 12, Tick=55), small_napalm=fx('expl_s.png', 0, 8),
    offset_napalm=fx('expl_s.png', 0, 8), large_napalm=fx('expl_l.png', 0, 12),
    orbital_hit=fx('orbital_hit.png', 0, 18, Tick=60, ZOffset=1023), blackout_hit=fx('blackout_hit.png', 0, 18, Tick=60, ZOffset=1023),
    blackout_sparks=fx('blackout_sparks.png', 0, 12, Tick=70, ZOffset=1023)),
 'orbitalrod': dict(up=fx('targetbeam.png', 0, 8, Tick=80), down=fx('targetbeam.png', 0, 8, Tick=80, ZOffset=2047)),
 'blackoutpulse': dict(up=fx('gridflicker.png', 0, 8, Tick=80), down=fx('gridflicker.png', 0, 8, Tick=80, ZOffset=2047)),
 'smoke_m': dict(idle=fx('smoke.png', 0, 10, Tick=90), start=fx('smoke.png', 0, 3, Tick=90), loop=fx('smoke.png', 3, 5, Tick=90), end=fx('smoke.png', 8, 2, Tick=90)),
 'smokey': dict(idle=fx('smoke_s.png', 0, 6, Tick=80)),
 'fire': {'1': fx('fire.png', 0, 8, Tick=80, ZOffset=1023), '2': fx('fire.png', 0, 8, Tick=90, ZOffset=1023),
          '3': fx('fire.png', 0, 8, Tick=70, ZOffset=1023), '4': fx('fire.png', 0, 8, Tick=100, ZOffset=1023)},
 'scorch_flames': dict(large_flame=fx('fire.png', 0, 8, Tick=80), medium_flame=fx('fire.png', 0, 8, Tick=80),
          small_flame=fx('fire.png', 0, 8, Tick=80), tiny_flame=fx('fire.png', 0, 8, Tick=80), smoke=fx('smoke_s.png', 0, 6, Tick=80)),
 'burn-l': dict(start=fx('fire.png', 0, 3), loop=fx('fire.png', 3, 5), end=fx('fire.png', 6, 2)),
 'burn-m': dict(start=fx('fire.png', 0, 3), loop=fx('fire.png', 3, 5), end=fx('fire.png', 6, 2)),
 'burn-s': dict(start=fx('fire.png', 0, 3), loop=fx('fire.png', 3, 5), end=fx('fire.png', 6, 2)),
 '120mm': dict(idle=fx('shell.png')), '50cal': dict(idle=fx('shell.png')),
 'dragon': dict(idle=fx('rocket.png', 0, 1, Facings=32)), 'missile': dict(idle=fx('rocket.png', 0, 1, Facings=32)),
 'scorches': dict(sc1=fx('scorch.png', 0), sc2=fx('scorch.png', 1), sc3=fx('scorch.png', 2), sc4=fx('scorch.png', 3), sc5=fx('scorch.png', 0), sc6=fx('scorch.png', 1)),
 'craters': dict(cr1=fx('crater.png', 0), cr2=fx('crater.png', 1), cr3=fx('crater.png', 2), cr4=fx('crater.png', 0), cr5=fx('crater.png', 1), cr6=fx('crater.png', 2)),
 'pips': {'groups': fx('groups.png', 0, 10), 'tag-primary': fx('tag-primary.png'), 'pip-empty': fx('pips.png', 0), 'pip-green': fx('pips.png', 1),
          'pip-yellow': fx('pips.png', 2), 'pip-gray': fx('pips.png', 3), 'pip-red': fx('pips.png', 4), 'pip-blue': fx('pips.png', 5)},
 'clock': dict(idle=fx('clock.png', 0, 32, Tick=40)),
 'powerdown': dict(disabled=fx('poweroff.png')), 'poweroff': dict(offline=fx('poweroff.png', 0, 2, Tick=160)),
 'allyrepair': dict(repair=fx('repair.png', 0, 2, Tick=160)), 'select': dict(repair=fx('repair.png', 0, 2, Tick=160)),
 'rallypoint': dict(flag=fx('rallyflag.png', 0, 4, Tick=150, Offset='5,-8'), circles=fx('circles.png', 0, 8, Tick=80)),
 'beacon': dict(arrow=fx('arrow.png', 0, 1, Offset='0,-28'), circles=fx('circles.png', 0, 8, Tick=80), clock=fx('beaconclock.png', 0, 32, Offset='0,-40'),
          orbitalicon=fx('poster-orbital.png', Offset='0,-42'), blackouticon=fx('poster-blackout.png', Offset='0,-42')),
 'moveflsh': dict(idle=fx('moveflash.png', 0, 5, Tick=80)),
 'overlay': {'build-valid': fx('overlay.png', 0), 'build-invalid': fx('overlay.png', 1), 'target-valid': fx('overlay.png', 0),
             'target-select': fx('overlay.png', 2), 'target-invalid': fx('overlay.png', 1)},
 'editor-overlay': dict(copy=fx('overlay.png', 2), paste=fx('overlay.png', 0)),
 'rank': {'rank-veteran-1': fx('rank.png', 0), 'rank-veteran-2': fx('rank.png', 1), 'rank-veteran-3': fx('rank.png', 2), 'rank-elite': fx('rank.png', 3)},
 'iconchevrons': dict(veteran=fx('rank.png', 0)),
 'crate-effects': dict(levelup=fx('levelup.png', 0, 8, Tick=120)),
 'mpspawn': dict(idle=fx('mpspawn.png')), 'waypoint': dict(idle=fx('waypoint.png')), 'camera': dict(idle=fx('camera.png')),
 'icon': dict(orbital=fx('power-orbital.png'), blackout=fx('power-blackout.png')),
 'resources': dict(data01=fx('data.png', 0, 3), data02=fx('data.png', 3, 3), data03=fx('data.png', 6, 3), data04=fx('data.png', 9, 3)),
 'dterm': dict(idle=fx('dterm.png', 0), glow=fx('dterm.png', 1, 6, Tick=120), icon=fx('dterm.png', 0)),
 'shroud': dict(shroud=fx('shroud.png', 0, 15), fog=fx('fog.png', 0, 15)),
}

def effect_seqs():
    out = []
    for img, seqs in EFFECTS.items():
        n = Node(img)
        for s, d in seqs.items():
            c = Node(s)
            for k, v in d.items():
                if k == 'Start' and v == 0: continue
                if k == 'Length' and v == 1: continue
                c.children.append(Node(k, str(v)))
            n.children.append(c)
        out.append(n)
    return out
