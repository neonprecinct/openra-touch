import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import miniyaml as M
from miniyaml import Node
from spec import *

def L(f): return M.load(RA + '/rules/' + f)
def srcmap(*files):
    d = {}
    for f in files:
        for n in L(f).children: d[n.key] = n
    return d

def strip(node, *keys):
    keep = []
    for c in node.children:
        k = c.key.lstrip('-')
        base = k.split('@')[0]
        if k in keys or base in keys: continue
        keep.append(c)
    node.children = keep

def setp(node, path, value):
    parts = path.split('.')
    n = node
    for p in parts[:-1]:
        c = n.get(p)
        if c is None: c = n.set(p, '')
        n = c
    n.set(parts[-1], value)

FTL = {}   # key -> text (simple value or attribute dict)
def ftl(key, text): FTL[key] = text

# ---------------------------------------------------------------- defaults
def defaults():
    d = L('defaults.yaml')
    keep = ['^ExistsInWorld','^SpriteActor','^1x1Shape','^2x1Shape','^2x2Shape','^3x2Shape','^GainsExperience',
            '^AutoTargetGround','^AutoTargetGroundAssaultMove','^AutoTargetAir','^AutoTargetAll','^AutoTargetAllAssaultMove',
            '^PlayerHandicaps','^GlobalBounty','^Vehicle','^TrackedVehicle','^Infantry','^Soldier','^NeutralPlane','^Plane',
            '^Helicopter','^BasicBuilding','^Building','^ScienceBuilding','^Defense','^BasicHusk','^Husk','^HelicopterHusk',
            '^DisableOnLowPower','^DisableOnLowPowerOrPowerDown','^DisabledByPowerOutage','^Selectable','^SelectableCombatUnit',
            '^SelectableSupportUnit','^SelectableEconomicUnit','^SelectableCombatBuilding','^SelectableBuilding','^CargoPips','^PrimaryBuilding']
    d.children = [c for c in d.children if c.key in keep]
    out = []
    for n in d.children:
        # drop RA-only mechanics
        n.children = [c for c in n.children if not (c.key.startswith('Inherits') and c.value in
                      ('^IronCurtainable','^InfantryExperienceHospitalOverrides','^ClassicFacingSpriteActor'))]
        strip(n, 'Repairable','Chronoshiftable','Parachutable','WithParachute','GpsDot','Cloneable','EdibleByLeap',
              'ChangesHealth@HOSPITAL','GrantConditionOnPrerequisite@HOSPITAL','GrantConditionOnDamageState@HOSPITAL',
              'GrantCondition@HOSPITAL','WithDecoration@REDCROSS','InfiltrateForTransform','InfiltrateForPowerOutage',
              'FrozenUnderFogUpdatedByGps','TakeCover','SpawnActorsOnSell','ClassicFacingBodyOrientation','RepairsUnits')
        if n.key in ('^Vehicle','^Husk','^HelicopterHusk'):
            n.children.insert(0, Node('Inherits@sprite', '^SpriteActor'))
        if n.key == '^Helicopter':
            strip(n, 'BodyOrientation')
        if n.key == '^Soldier':
            wib = n.get('WithInfantryBody'); wib.children = []
        if n.key == '^Infantry':
            c = n.get('Crushable'); c.set('CrushSound', 'squish.wav')
            strip(n, 'DetectCloaked', 'DeathSounds@BURNED', 'DeathSounds@ZAPPED')
            n.get('DeathSounds@NORMAL').set('DeathTypes', 'DefaultDeath, BulletDeath, SmallExplosionDeath, ExplosionDeath, FireDeath, ElectricityDeath')
        if n.key == '^BasicBuilding':
            b = n.get('Building'); b.set('BuildSounds', 'place.wav'); b.set('UndeploySounds', 'cash.wav')
            s = n.get('SoundOnDamageTransition'); s.set('DamagedSounds', 'expl_small.wav'); s.set('DestroyedSounds', 'expl_building.wav')
        if n.key == '^Building':
            n.get('Sellable').set('SellSounds', 'cash.wav')
        if n.key == '^ScienceBuilding':
            pass
        if n.key == '^GainsExperience':
            n.get('GainsExperience').set('LevelUpImage', 'crate-effects')
        out.append(n)
    # husk template: Husk locomotor/terrain names
    return out

# ---------------------------------------------------------------- structures
def footprint_shape(dims):
    return {'1,1':'^1x1Shape','2,1':'^2x1Shape','2,2':'^2x2Shape','3,2':'^3x2Shape'}.get(dims)

def structures():
    S = srcmap('structures.yaml')
    out = []
    for aid, (fac, src, name, desc, ex) in BUILDINGS.items():
        n = S[src].clone(); n.key = aid
        strip(n, 'ProvidesPrerequisite','InfiltrateForSupportPower','InfiltrateForSupportPowerReset','InfiltrateForCash',
              'InfiltrateForExploration','WithBuildingBib','WithProductionDoorOverlay','SequencePlaceBuildingPreview',
              'ActorPreviewPlaceBuildingPreview','RevealsShroud@GAPGEN','GpsPower','WithIdleOverlay','HitShape',
              'WithDeathAnimation','WithBuildingPlacedAnimation','ConyardChronoReturn','TransformsIntoRepairable',
              'WithResupplyAnimation','WithSupportPowerActivationAnimation','WithTurretAttackAnimation','DetectCloaked',
              'ClassicFacingBodyOrientation','BodyOrientation','GrantExternalConditionToProduced','ExternalCondition@JAMMED',
              'SupportPowerChargeBar' if src=='ATEK' else '__none__')
        n.children = [c for c in n.children if c.key != 'Inherits@shape']
        if 'fp' in ex:
            b = n.get('Building'); b.set('Footprint', ex['fp']); b.set('Dimensions', ex['dims']); b.remove('LocalCenterOffset')
        dims = n.get('Building').val('Dimensions', '1,1') if n.get('Building') else '1,1'
        shp = footprint_shape(dims)
        if shp: n.children.insert(1, Node('Inherits@shape', shp))
        else:
            w, h = [int(x) for x in dims.split(',')]
            hs = Node('HitShape'); hs.children = [Node('UseTargetableCellsOffsets','true'), Node('Type','Rectangle',[Node('TopLeft','%d, %d'%(-512*w,-512*h)), Node('BottomRight','%d, %d'%(512*w,512*h))])]
            n.children.append(hs)
        sel = n.get('Selectable')
        if sel is not None and sel.get('Bounds') is not None:
            w, h = [int(x) for x in dims.split(',')]
            sel.set('Bounds', '%d, %d' % (1024*w, 1024*h))
        bu = n.get('Buildable')
        bu.set('Prerequisites', PREREQ[aid]); bu.set('Description', 'actor-%s.description' % aid)
        n.get('Tooltip').set('Name', 'actor-%s.name' % aid)
        ftl('actor-%s' % aid, {'name': name, 'description': desc})
        if 'cost' in ex: n.get('Valued').set('Cost', str(ex['cost']))
        n.children.append(Node('ProvidesPrerequisite@buildingname'))
        inf = 'riot' if fac == 'police' else 'hkr'
        eng = 'peng' if fac == 'police' else 'heng'
        sos = Node('SpawnActorsOnSell', '', [Node('ActorTypes', ','.join([inf]*3)), Node('GuaranteedActorTypes', inf)])
        if src not in ('GUN','AGUN','SAM'): n.children.append(sos)
        if src == 'FACT':
            n.children.append(Node('ProvidesPrerequisite@faction', '', [Node('Prerequisite', 'structures.' + fac)]))
            n.get('Transforms').set('IntoActor', 'pmcv' if fac == 'police' else 'hmcv')
            sos.set('GuaranteedActorTypes', '%s, %s' % (inf, eng))
        if src == 'POWR':
            n.children.append(Node('ProvidesPrerequisite@anypower', '', [Node('Prerequisite', 'anypower')]))
        if src in ('TENT','BARR'):
            n.children.append(Node('ProvidesPrerequisite@barracks', '', [Node('Prerequisite', 'barracks')]))
        if src in ('ATEK','STEK'):
            n.children.append(Node('ProvidesPrerequisite@techcenter', '', [Node('Prerequisite', 'techcenter')]))
        if src == 'PROC':
            n.get('FreeActor').set('Actor', 'ptruck' if fac == 'police' else 'hvan')
            n.get('DockHost').set('DockOffset', '0, 1c0, 0')
        if src == 'HPAD':
            pass
        if src == 'MSLO':
            n.get('Building').set('Footprint', 'xx'); n.get('Building').set('Dimensions', '2,1')
            np = n.get('NukePower')
            np.children = [c for c in np.children if c.key not in ('Icon','Name','Description','MissileWeapon','MissileImage',
                'BeginChargeSpeechNotification','EndChargeSpeechNotification','IncomingSpeechNotification',
                'BeginChargeTextNotification','EndChargeTextNotification','IncomingTextNotification','BeaconPoster','SpawnOffset','Cursor')]
            if fac == 'police':
                np.set('Icon', 'orbital'); np.set('Cursor', 'nuke')
                np.set('Name', 'actor-puplink.power-name'); np.set('Description', 'actor-puplink.power-description')
                np.set('MissileWeapon', 'OrbitalStrike'); np.set('MissileImage', 'orbitalrod')
                np.set('SkipAscent', 'true'); np.set('FlightVelocity', '1')
                np.set('BeginChargeSpeechNotification', 'OrbitalCharging'); np.set('EndChargeSpeechNotification', 'OrbitalReady')
                np.set('IncomingSpeechNotification', 'OrbitalDetected')
                np.set('BeginChargeTextNotification', 'notification-orbital-charging'); np.set('EndChargeTextNotification', 'notification-orbital-ready')
                np.set('IncomingTextNotification', 'notification-orbital-detected')
                np.set('BeaconPoster', 'orbitalicon')
                ftl('actor-puplink', {'name': name, 'description': desc, 'power-name': 'Orbital Enforcement Strike',
                    'power-description': 'A satellite drops a kinetic rod on the target.\nThe enemy sees a targeting beam first.\nSame power as the Blackout Virus.'})
            else:
                np.set('Icon', 'blackout'); np.set('Cursor', 'nuke')
                np.set('Name', 'actor-hnode.power-name'); np.set('Description', 'actor-hnode.power-description')
                np.set('MissileWeapon', 'BlackoutVirus'); np.set('MissileImage', 'blackoutpulse')
                np.set('SkipAscent', 'true'); np.set('FlightVelocity', '1')
                np.set('BeginChargeSpeechNotification', 'BlackoutCharging'); np.set('EndChargeSpeechNotification', 'BlackoutReady')
                np.set('IncomingSpeechNotification', 'BlackoutDetected')
                np.set('BeginChargeTextNotification', 'notification-blackout-charging'); np.set('EndChargeTextNotification', 'notification-blackout-ready')
                np.set('IncomingTextNotification', 'notification-blackout-detected')
                np.set('BeaconPoster', 'blackouticon')
                ftl('actor-hnode', {'name': name, 'description': desc, 'power-name': 'Blackout Virus',
                    'power-description': 'Overloads the power grid in the target district.\nTransformers, vehicles and buildings explode,\nthen survivors are disabled for a few seconds.\nThe enemy sees the grid flicker first.\nSame power as the Orbital Enforcement Strike.'})
            np.set('FlightDelay', '400'); np.set('ChargeInterval', '13500')
        if src in ('GUN','AGUN','SAM'):
            n.get('Buildable').set('Queue', 'Defense')
        out.append(n)
    # prerequisite aliases (tooltips shown in "Requires:")
    for alias, nm in (('barracks','Barracks'), ('techcenter','Tech Center'), ('anypower','Power Plant')):
        out.append(Node(alias.upper(), '', [Node('Interactable'), Node('Tooltip', '', [Node('Name', 'actor-%s-name' % alias)])]))
        FTL['actor-%s-name' % alias] = nm
    return out

# ---------------------------------------------------------------- units
HUSKS = {}
def units():
    S = srcmap('vehicles.yaml', 'infantry.yaml', 'aircraft.yaml')
    out = []
    for aid, (fac, src, name, desc, ex) in UNITS.items():
        n = S[src].clone(); n.key = aid
        strip(n, 'ProducibleWithLevel','WithProductionIconOverlay','Armament@GARRISONED','Armament@GARRISONEDSECONDARY',
              'WithInfantryBody@PARACHUTE','TakeCover','RepairsBridges','WithIdleOverlay','GpsDot','HarvesterHuskModifier',
              'WithHarvestAnimation','WithDockingAnimation','WithHarvesterSpriteBody','WithFacingSpriteBody','RevealsShroud@GAPGEN',
              'TransferTimedExternalConditionOnTransform','Selectable' if src in ('2TNK','3TNK') else '__none__')
        n.children = [c for c in n.children if c.key not in ('-WithFacingSpriteBody',)]
        bu = n.get('Buildable')
        bu.set('Prerequisites', PREREQ[aid]); bu.set('Description', 'actor-%s.description' % aid)
        tt = n.get('Tooltip'); tt.set('Name', 'actor-%s.name' % aid)
        if tt.get('GenericName'): tt.remove('GenericName')
        ftl('actor-%s' % aid, {'name': name, 'description': desc})
        if src in ('2TNK','3TNK','HARV','MCV','HELI','HIND','1TNK'):
            n.remove('SpawnActorOnDeath')
            n.children.append(Node('SpawnActorOnDeath', '', [Node('Actor', aid + '.husk')]))
            HUSKS[aid] = src
        if src == 'HARV':
            n.get('Harvester').set('Resources', 'Data'); n.get('StoresResources').set('Resources', 'Data')
            n.children.append(Node('WithFacingSpriteBody'))
            pips = n.get('WithStoresResourcesPipsDecoration').get('ResourceSequences'); pips.children = [Node('Data', 'pip-blue')]
            n.get('Harvester').set('HarvestFacings', '0')
        else:
            if src not in ('E1','E3','E6'):
                n.children.append(Node('WithFacingSpriteBody'))
        if src == 'MCV':
            n.get('Transforms').set('IntoActor', 'phq' if fac == 'police' else 'hhq')
        if src in ('HELI','HIND'):
            n.get('Rearmable').set('RearmActors', 'phpad' if fac == 'police' else 'hnest')
        if aid in HIDE_TURRET:
            strip(n, 'WithSpriteTurret', 'Cargo', 'Inherits@CARGOPIPS', 'WithCargoPipsDecoration')
            n.get('Mobile').set('Speed', '180')
            n.get('Mobile').set('Locomotor', 'hover')
        if src == 'E6':
            v = n.get('Voiced')
            if v: v.set('VoiceSet', 'EngineerVoice')
        if src in ('E1','E3','E6'):
            vs = n.get('Voiced') or n.set('Voiced', '')
            if src != 'E6':
                vs.set('VoiceSet', 'PoliceVoice' if fac == 'police' else 'HackerVoice')
        if src not in ('E1','E3','E6'):
            vs = n.get('Voiced') or n.set('Voiced', '')
            vs.set('VoiceSet', 'PoliceVehicleVoice' if fac == 'police' else 'HackerVehicleVoice')
        if aid == 'spider' or aid == 'rmech':
            n.get('Mobile').set('Locomotor', 'walker')
        out.append(n)
    return out

def husks():
    H = srcmap('husks.yaml')
    out = []
    for aid, src in HUSKS.items():
        fac = UNITS[aid][0]
        if src in ('HELI','HIND'):
            n = H[src + '.Husk'].clone()
            strip(n, 'WithIdleOverlay', 'RevealsShroud@GAPGEN')
            n.get('RenderSprites').set('Image', aid)
        else:
            base = {'2TNK':'2TNK.Husk','3TNK':'3TNK.Husk','HARV':'HARV.EmptyHusk','MCV':'MCV.Husk','1TNK':'2TNK.Husk'}[src]
            n = H[base].clone()
            strip(n, 'ThrowsParticle', 'InfiltrateForTransform')
            rs = n.get('RenderSprites') or n.set('RenderSprites', '')
            rs.set('Image', aid + '.husk')
            t = n.get('TransformOnCapture')
            if t: t.set('IntoActor', aid)
        n.key = aid + '.husk'
        tt = n.get('Tooltip'); tt.set('Name', 'actor-%s-husk-name' % aid)
        FTL['actor-%s-husk-name' % aid] = 'Wrecked ' + UNITS[aid][2]
        out.append(n)
    return out

# ---------------------------------------------------------------- misc
def misc():
    S = srcmap('misc.yaml')
    out = []
    for k in ('mpspawn', 'waypoint', 'CAMERA'):
        out.append(S[k].clone())
    t = S['MINE'].clone(); t.key = 'dterm'
    t.get('Tooltip').set('Name', 'actor-dterm-name'); FTL['actor-dterm-name'] = 'Data Terminal'
    t.get('RadarColorFromTerrain').set('Terrain', 'Data'); t.get('AppearsOnMapPreview').set('Terrain', 'Data')
    t.set('SeedsResource', '', [Node('ResourceType', 'Data'), Node('Interval', '55')])
    t.set('WithIdleOverlay', '', [Node('Sequence', 'glow'), Node('Palette', 'effect')])
    out.append(t)
    cp = Node('swat.colorpicker', '', [Node('Inherits', 'swat'), Node('-Buildable'), Node('-MapEditorData'),
        Node('RenderSprites', '', [Node('Image', 'swat'), Node('Palette', 'colorpicker')])])
    out.append(cp)
    # neutral TS-style skyline blocks (indestructible scenery that blocks movement)
    sys.path.insert(0, '/workspace/cyber-rts/art'); import manifest as AM
    FTL['actor-citybuilding-name'] = 'City Block'
    out.append(Node('^CityBuilding', '', [Node('Interactable'), Node('Tooltip', '', [Node('Name', 'actor-citybuilding-name'), Node('ShowOwnerRow', 'false')]),
        Node('RenderSprites'), Node('WithSpriteBody'), Node('BodyOrientation', '', [Node('QuantizedFacings', '1')]), Node('FrozenUnderFog'),
        Node('AppearsOnRadar'), Node('RadarColorFromTerrain', '', [Node('Terrain', 'Building')]), Node('AppearsOnMapPreview', '', [Node('Terrain', 'Building')]),
        Node('MapEditorData', '', [Node('Categories', 'City')])]))
    for cid, (w, h, ht) in AM.CITY.items():
        out.append(Node(cid, '', [Node('Inherits', '^CityBuilding'), Node('Building', '', [Node('Footprint', ' '.join(['x' * w] * h)), Node('Dimensions', '%d,%d' % (w, h))])]))
    return out
