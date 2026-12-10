import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import miniyaml as M
from miniyaml import Node
from spec import *
from rules import *

# --------------------------------------------------------------- sounds mapping for RA .aud names
def snd_for_weapon(wname, field, old):
    w = wname.lower()
    if field in ('ImpactSounds',):
        if 'nuke' in old or 'kaboom' in old: return 'expl_large.wav'
        return 'expl_small.wav'
    if any(k in w for k in ('carbine','mg','chaingun','vulcan','m60','pistol','zsu','flak')): return 'mg.wav'
    if any(k in w for k in ('hellfire','dragon','redeye','nike','maverick','stinger')): return 'rocket.wav'
    if '105' in w or 'turretgun' in w: return 'cannon_heavy.wav'
    return 'cannon.wav'

def collect_weapons(actors):
    used = set()
    for a in actors:
        def walk(n):
            for c in n.children:
                if c.key in ('Weapon','EmptyWeapon','MissileWeapon','Explosion','Weapons') and c.value:
                    for v in c.value.split(','): used.add(v.strip())
                walk(c)
        walk(a)
    return used

def weapons(actors):
    W = {}
    order = []
    for f in sorted(os.listdir(RA + '/weapons')):
        for n in M.load(RA + '/weapons/' + f).children:
            W[n.key] = n; order.append(n.key)
    used = collect_weapons(actors) | {'OrbitalStrike', 'BlackoutVirus'}
    # add superweapons
    for nm in ('OrbitalStrike', 'BlackoutVirus'):
        a = W['Atomic'].clone(); a.key = nm
        W[nm] = a; order.append(nm)
    # resolve inherits closure
    need = set()
    def add(k):
        if k in need or k not in W: return
        need.add(k)
        for c in W[k].children:
            if c.key.startswith('Inherits'): add(c.value)
    for u in used: add(u)
    out = []
    for k in order:
        if k not in need: continue
        n = W[k].clone()
        def fix(node, wname):
            for c in node.children:
                if c.value and '.aud' in c.value:
                    c.value = snd_for_weapon(wname, c.key, c.value)
                fix(c, wname)
        fix(n, k)
        if k == 'OrbitalStrike':
            n.get('Warhead@4Eff_impact').set('Explosions', 'orbital_hit')
            n.get('Warhead@4Eff_impact').set('ImpactSounds', 'orbital_impact.wav')
            n.get('Warhead@8Eff_areanuke1').set('ImpactSounds', 'expl_large.wav')
            n.set('Report', 'orbital_lock.wav')
        if k == 'BlackoutVirus':
            n.get('Warhead@4Eff_impact').set('Explosions', 'blackout_hit')
            n.get('Warhead@4Eff_impact').set('ImpactSounds', 'blackout_impact.wav')
            n.get('Warhead@8Eff_areanuke1').set('ImpactSounds', 'expl_large.wav')
            n.set('Report', 'blackout_warn.wav')
            # extra flavour only (no damage): grid-overload sparks and a short disable on survivors
            n.children.append(Node('Warhead@30Disable', 'GrantExternalCondition', [
                Node('Range', '5c0'), Node('Duration', '150'), Node('Condition', 'blackout'),
                Node('ValidTargets', 'Vehicle, Structure, Defense'), Node('Delay', '25')]))
            n.children.append(Node('Warhead@31Sparks', 'CreateEffect', [
                Node('Explosions', 'blackout_sparks'), Node('Delay', '10'), Node('ImpactActors', 'false'),
                Node('ValidTargets', 'Ground, Water, Air')]))
        if k == 'Atomic': continue
        out.append(n)
    return out

def world():
    d = L('world.yaml')
    bw = d.get('^BaseWorld'); w = d.get('World'); ew = d.get('EditorWorld')
    strip(w, 'WithResourceAnimation'); strip(bw, 'Faction', 'ChronoVortexRenderer', 'Locomotor@NAVAL', 'Locomotor@LANDINGCRAFT', 'WithResourceAnimation', 'WithResourceAnimation@GEMS')
    bw.get('MusicPlaylist').children = []
    for c in bw.children:
        if c.key.startswith('Locomotor@'):
            ts = c.get('TerrainSpeeds')
            ts.children = [x for x in ts.children if x.key not in ('Ore','Gems','Beach','Rough')]
            ts.children.append(Node('Data', ts.val('Clear', '100')))
            ts.children.append(Node('Sidewalk', ts.val('Clear', '100')))
            if c.get('Crushes'): c.set('Crushes', c.val('Crushes').replace('mine, ', '').replace(', mine', '').replace(', crate', '').replace('crate', 'infantry' if False else 'crate'))
    # hover bikes: fast, can also cross water canals
    hov = Node('Locomotor@HOVER', '', [Node('Name', 'hover'), Node('Crushes', 'crate'), Node('TerrainSpeeds', '', [
        Node('Clear', '100'), Node('Road', '125'), Node('Bridge', '125'), Node('Data', '100'), Node('Sidewalk', '100'), Node('Water', '80')])])
    wlk = Node('Locomotor@WALKER', '', [Node('Name', 'walker'), Node('Crushes', 'wall, infantry, crate'), Node('TerrainSpeeds', '', [
        Node('Clear', '100'), Node('Road', '110'), Node('Bridge', '110'), Node('Data', '100'), Node('Sidewalk', '100')])])
    i = [x.key for x in bw.children].index('TerrainRenderer')
    bw.children[i:i] = [hov, wlk]
    sr = bw.get('ShroudRenderer')
    sr.children = [Node('Sequence', 'shroud'), Node('ShroudVariants', 'shroud'), Node('FogVariants', 'fog'),
                   Node('Index', '1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15')]
    facs = []
    for fid, f in FACTIONS.items():
        facs.append(Node('Faction@' + fid, '', [Node('Name', 'faction-%s.name' % fid), Node('InternalName', fid),
            Node('Side', f['side']), Node('Description', 'faction-%s.description' % fid)]))
        ftl('faction-' + fid, {'name': f['name'], 'description': f['desc']})
    facs.append(Node('Faction@random', '', [Node('Name', 'faction-random.name'), Node('InternalName', 'Random'),
        Node('RandomFactionMembers', 'police, hackers'), Node('Side', 'Random'), Node('Description', 'faction-random.description')]))
    ftl('faction-random', {'name': 'Any', 'description': 'Random faction\n A random faction is chosen when the game starts.'})
    i = [x.key for x in bw.children].index('ShroudRenderer') + 1
    bw.children[i:i] = facs
    rr = bw.get('ResourceRenderer'); rr.children = [Node('ResourceTypes', '', [Node('Data', '', [
        Node('Sequences', 'data01, data02, data03, data04'), Node('Palette', 'effect'), Node('Name', 'resource-data')])])]
    ftl('resource-data', 'Data Credits')
    strip(w, 'LegacyBridgeLayer', 'CrateSpawner', 'StartingUnits', 'ObjectivesPanel')
    w.get('SmudgeLayer@SCORCH').set('SmokeImage', 'scorch_flames')
    for wn in (w, ew):
        layer = wn.get('ResourceLayer') or wn.get('EditorResourceLayer')
        layer.get('ResourceTypes').children = [Node('Data', '', [Node('ResourceIndex', '1'), Node('TerrainType', 'Data'),
            Node('AllowedTerrainTypes', 'Clear, Road, Sidewalk'), Node('MaxDensity', '12')])]
    su = []
    for fid in FACTIONS:
        mcv = 'pmcv' if fid == 'police' else 'hmcv'
        inf = 'riot' if fid == 'police' else 'hkr'
        light = 'riot,riot,riot,peng,intc,papc' if fid == 'police' else 'hkr,hkr,hkr,cyb,cyb,bike,hcar'
        heavy = light + (',swat,swat,rmech' if fid == 'police' else ',spider,spider,hcar')
        su.append(Node('StartingUnits@mcvonly' + fid, '', [Node('Class', 'none'), Node('ClassName', 'options-starting-units.mcv-only'),
            Node('Factions', fid), Node('BaseActor', mcv)]))
        su.append(Node('StartingUnits@light' + fid, '', [Node('Class', 'light'), Node('ClassName', 'options-starting-units.light-support'),
            Node('Factions', fid), Node('BaseActor', mcv), Node('SupportActors', light), Node('InnerSupportRadius', '3'), Node('OuterSupportRadius', '5')]))
        su.append(Node('StartingUnits@heavy' + fid, '', [Node('Class', 'heavy'), Node('ClassName', 'options-starting-units.heavy-support'),
            Node('Factions', fid), Node('BaseActor', mcv), Node('SupportActors', heavy), Node('InnerSupportRadius', '3'), Node('OuterSupportRadius', '5')]))
    i = [x.key for x in w.children].index('MapStartingLocations')
    w.children[i:i] = su
    w.children.append(Node('ObjectivesPanel', '', [Node('PanelName', 'SKIRMISH_STATS')]))
    w.get('ColorPickerManager').set('PreviewActor', 'swat.colorpicker')
    w.get('ColorPickerManager').set('PresetColors', '2F86F2, F2BC18, C718F2, 18E0F2, F50606, F57606, DDB8FF, 79CEF2, F861A4, 280DF6, 98331F, 34BA93, FFFFFF, 9AA4B8, 6A3CF2, F2E218')
    strip(ew, 'TilingPathTool')
    ew.children = [c for c in ew.children if not (c.key.startswith('Inherits@MapGenerators'))]
    ew.get('BuildableTerrainOverlay').set('AllowedTerrainTypes', 'Clear, Road, Sidewalk')
    return d.children

def player():
    d = L('player.yaml')
    p = d.get('Player'); bp = d.get('^BasePlayer')
    bp.get('PlayerResources').get('ResourceValues').children = [Node('Data', '25')]
    strip(p, 'ClassicProductionQueue@Ship', 'GpsWatcher', 'FrozenActorLayer@dummy', 'PlayerRadarTerrain@dummy')
    return d.children

def ai():
    d = L('ai.yaml')
    p = d.get('Player')
    strip(p, 'ModularBot@NavalAI', 'GrantConditionOnBotOwner@naval')
    for _m in [c.key for c in p.children if c.key.startswith('MinelayerBotModule')]: strip(p, _m)
    def mapnames(v):
        out = []
        for x in v.split(','):
            x = x.strip()
            if not x: continue
            if x.lower() in RAMAP: out += RAMAP[x.lower()]
            else: out.append('__drop__' + x)
        return out
    listkeys = ('ConstructionYardTypes','RefineryTypes','PowerTypes','ProductionTypes','SiloTypes','DefenseTypes','TechTypes',
        'HarvesterTypes','ResourceCreatorTypes','EnemyBaseBuildingTypes','McvTypes','McvFactoryTypes','ExcludeFromSquadsTypes',
        'NavalProductionTypes','NavalUnitsTypes','AirUnitsTypes','ProtectionTypes','ConstructionYardTypes','UnitsToBuild',
        'BarracksTypes','VehiclesFactoryTypes','AntiAirTypes','CapturingActorTypes','CapturableActorTypes','IgnoredEnemyTargetTypes',
        'StaticAntiAirTypes','SupportBuildings','ExcludeFromSquadsTypes','DozerTypes')
    def fixnode(n, parent_key=''):
        newch = []
        for c in n.children:
            if c.key in listkeys and c.value and c.key not in ('IgnoredEnemyTargetTypes',):
                names = [x for x in mapnames(c.value) if not x.startswith('__drop__')]
                c.value = ', '.join(dict.fromkeys(names))
                if not c.value: continue
                newch.append(c); continue
            if c.key in ('BuildingLimits','BuildingFractions','UnitsToBuild','UnitLimits','UnitDelays','BuildingDelays'):
                ch = []
                for x in c.children:
                    for nm in mapnames(x.key):
                        if not nm.startswith('__drop__'): ch.append(Node(nm, x.value))
                c.children = ch
                newch.append(c); continue
            if c.key == 'ValuableResourceTypes': c.value = 'Data'
            fixnode(c, c.key)
            newch.append(c)
        n.children = newch
    fixnode(p)
    # support power decisions: our two superweapons share the nuke order name
    spm = p.get('SupportPowerBotModule')
    dec = spm.get('Decisions')
    dec.children = [c for c in dec.children if c.key == 'nukepower']
    # strip AI modules referring to naval
    p.children = [c for c in p.children if 'naval' not in c.key.lower() or c.key.startswith('HarvesterBotModule')]
    for c in p.children:
        rc = c.get('RequiresCondition')
        if rc and 'naval' in rc.value:
            rc.value = ' || '.join(x.strip() for x in rc.value.split('||') if 'naval' not in x)
    return d.children

def add_blackout_conditions(actors):
    """Blackout Virus leaves survivors disabled for a few seconds: pause moving, attacking and producing."""
    for a in actors:
        if a.key.startswith('^') and a.key not in ('^Vehicle', '^Building', '^Helicopter'): pass
        keys = [c.key for c in a.children]
        is_target = a.key in ('^Vehicle', '^BasicBuilding', '^Helicopter')
        if is_target:
            a.children.append(Node('ExternalCondition@BLACKOUT', '', [Node('Condition', 'blackout')]))
            a.children.append(Node('WithColoredOverlay@BLACKOUT', '', [Node('RequiresCondition', 'blackout'), Node('Color', '0820406E')]))
        for c in a.children:
            base = c.key.split('@')[0]
            if base in ('Mobile', 'AttackTurreted', 'AttackFrontal', 'AttackAircraft', 'Production', 'AttackOmni'):
                pc = c.get('PauseOnCondition')
                if pc is None: c.children.append(Node('PauseOnCondition', 'blackout'))
                elif 'blackout' not in pc.value: pc.value = '(' + pc.value + ') || blackout'
