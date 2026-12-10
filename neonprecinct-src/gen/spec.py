# Neon Precinct actor spec: our actors, the RA actor whose stats they borrow, and art info.
MOD = 'neonprecinct'
SRC = '/workspace/openra-android/src'
RA = SRC + '/mods/ra'
OUT = SRC + '/mods/' + MOD

FACTIONS = {
    'police': dict(name='Metropolitan Police', side='Police',
        desc='Metropolitan Police\n Militarized city police: SWAT tanks, armored cruisers, drones.\n Superweapon: Orbital Enforcement Strike'),
    'hackers': dict(name='The Hackers', side='Hackers',
        desc='The Hackers\n Rebel hacker crews: spider mechs, hacked cars, hover bikes.\n Superweapon: Blackout Virus'),
}

# id: (faction, ra_source, name, description, extra)
# Buildings
BUILDINGS = {
 'phq':    ('police','FACT','MPD Precinct HQ','Builds structures.', dict(fp='xxx xxx xxx', dims='3,3', cost=2000)),
 'psub':   ('police','POWR','Grid Substation','Provides power for other structures.', dict(fp='xx xx', dims='2,2')),
 'pdepot': ('police','PROC','Asset Seizure Depot','Processes credits from data terminals.\nComes with an Armored Cash Truck.', dict(fp='_x_ xxx x==', dims='3,3')),
 'pbar':   ('police','TENT','Police Barracks','Trains officers.', dict(fp='xx xx', dims='2,2')),
 'pmotor': ('police','WEAP','Motor Pool','Produces police vehicles.', dict()),
 'phpad':  ('police','HPAD','Helipad','Produces and rearms police drones.', dict(fp='xx xx', dims='2,2')),
 'ptower': ('police','DOME','Surveillance Tower','Provides an overview of the battlefield.\nRequires power to operate.', dict(fp='xx xx', dims='2,2')),
 'plab':   ('police','ATEK','Cyber Lab','Provides advanced police technology.', dict(fp='xx xx', dims='2,2')),
 'puplink':('police','MSLO','Orbital Uplink','Calls down an Orbital Enforcement Strike.\nRequires power to operate.', dict()),
 'pturret':('police','GUN','Auto-Turret','Automated anti-armor turret.', dict()),
 'paa':    ('police','AGUN','Flak Post','Anti-air gun post.\nRequires power to operate.', dict()),
 'hhq':    ('hackers','FACT','Hideout','Builds structures.', dict(fp='xxx xxx xxx', dims='3,3', cost=2000)),
 'hgen':   ('hackers','POWR','Tapped Generator','Provides power stolen from the city grid.', dict(fp='xx xx', dims='2,2')),
 'hden':   ('hackers','PROC','Data Den','Processes credits from data terminals.\nComes with a Hacker Van.', dict(fp='_x_ xxx x==', dims='3,3')),
 'hsafe':  ('hackers','BARR','Safehouse','Trains hackers and cyborgs.', dict(fp='xx xx', dims='2,2')),
 'hchop':  ('hackers','WEAP','Chop Shop','Produces hacked vehicles.', dict()),
 'hnest':  ('hackers','HPAD','Drone Nest','Produces and rearms gun drones.', dict(fp='xx xx', dims='2,2')),
 'hsig':   ('hackers','DOME','Signal Tower','Provides an overview of the battlefield.\nRequires power to operate.', dict(fp='xx xx', dims='2,2')),
 'hfarm':  ('hackers','STEK','Server Farm','Provides advanced hacker technology.', dict(fp='xxx xxx', dims='3,2')),
 'hnode':  ('hackers','MSLO','Blackout Node','Launches the Blackout Virus.\nRequires power to operate.', dict()),
 'hturret':('hackers','GUN','Hacked Turret','Stolen anti-armor turret.', dict()),
 'hsam':   ('hackers','SAM','Signal Jammer SAM','Anti-air missile launcher.\nRequires power to operate.', dict()),
}

UNITS = {
 # police
 'riot':   ('police','E1','Riot Officer','Shield infantry with a carbine.\n  Strong vs Infantry\n  Weak vs Vehicles, Aircraft', dict()),
 'peng':   ('police','E6','MPD Engineer','Repairs and captures buildings.\n  Unarmed', dict()),
 'intc':   ('police','JEEP','Interceptor','Fast cop car with a roof gun.\n  Strong vs Infantry\n  Weak vs Tanks', dict()),
 'papc':   ('police','APC','APC','Armored transport for officers.\n  Strong vs Infantry\n  Weak vs Tanks', dict()),
 'swat':   ('police','2TNK','SWAT Tank','Main battle tank with a riot blade.\n  Strong vs Vehicles, Infantry\n  Weak vs Aircraft', dict()),
 'rmech':  ('police','3TNK','Riot Mech','Heavy walker with twin stun cannons.\n  Strong vs Vehicles\n  Weak vs Aircraft', dict()),
 'pdrone': ('police','HELI','Police Drone','Armed police drone with missiles.\n  Strong vs Vehicles, Aircraft\n  Weak vs Infantry', dict()),
 'ptruck': ('police','HARV','Armored Cash Truck','Collects credits from data terminals.\n  Unarmed', dict()),
 'pmcv':   ('police','MCV','Mobile Precinct','Deploys into an MPD Precinct HQ.\n  Unarmed', dict()),
 # hackers
 'hkr':    ('hackers','E1','Street Hacker','Hooded runner with an SMG.\n  Strong vs Infantry\n  Weak vs Vehicles, Aircraft', dict()),
 'cyb':    ('hackers','E3','Cyborg Heavy','Arm-cannon cyborg with rockets.\n  Strong vs Vehicles, Aircraft\n  Weak vs Infantry', dict()),
 'heng':   ('hackers','E6','Hacker Engineer','Hacks and captures enemy buildings,\nrepairs friendly ones.\n  Unarmed', dict()),
 'bike':   ('hackers','JEEP','Hover Bike','Fast hover scout with a gun.\n  Strong vs Infantry\n  Weak vs Tanks', dict()),
 'hcar':   ('hackers','1TNK','Hacked Cruiser','Stolen cop car with welded armor and a cannon.\n  Strong vs Light vehicles\n  Weak vs Infantry, Aircraft', dict()),
 'spider': ('hackers','3TNK','Spider Mech','Heavy spider walker with twin cannons.\n  Strong vs Vehicles\n  Weak vs Aircraft', dict()),
 'gdrone': ('hackers','HIND','Gun Drone','Jury-rigged flying chain gun.\n  Strong vs Infantry, Light vehicles\n  Weak vs Tanks, Aircraft', dict()),
 'hvan':   ('hackers','HARV','Hacker Van','Collects credits from data terminals.\n  Unarmed', dict()),
 'hmcv':   ('hackers','MCV','Hideout Rig','Deploys into a Hideout.\n  Unarmed', dict()),
}

# RA name -> our names (for AI lists and generic references)
RAMAP = {
 'fact':['phq','hhq'], 'powr':['psub','hgen'], 'apwr':[], 'proc':['pdepot','hden'], 'tent':['pbar'], 'barr':['hsafe'],
 'weap':['pmotor','hchop'], 'hpad':['phpad','hnest'], 'afld':[], 'dome':['ptower','hsig'], 'atek':['plab'], 'stek':['hfarm'],
 'mslo':['puplink','hnode'], 'gun':['pturret','hturret'], 'agun':['paa'], 'sam':['hsam'], 'pbox':[], 'hbox':[], 'ftur':[], 'tsla':[],
 'e1':['riot','hkr'], 'e3':['cyb'], 'e6':['peng','heng'], 'jeep':['intc','bike'], 'apc':['papc'], '1tnk':['hcar'], '2tnk':['swat'],
 '3tnk':['rmech','spider'], 'heli':['pdrone'], 'hind':['gdrone'], 'harv':['ptruck','hvan'], 'mcv':['pmcv','hmcv'],
 'mine':['dterm'], 'gmine':[],
}

PREREQ = {
 'phq': '~disabled', 'hhq': '~disabled',
 'psub': '~structures.police, ~techlevel.infonly', 'hgen': '~structures.hackers, ~techlevel.infonly',
 'pbar': 'anypower, ~structures.police, ~techlevel.infonly', 'hsafe': 'anypower, ~structures.hackers, ~techlevel.infonly',
 'pdepot': 'anypower, ~structures.police, ~techlevel.infonly', 'hden': 'anypower, ~structures.hackers, ~techlevel.infonly',
 'pmotor': 'pdepot, ~techlevel.low', 'hchop': 'hden, ~techlevel.low',
 'ptower': 'pdepot, ~techlevel.medium', 'hsig': 'hden, ~techlevel.medium',
 'phpad': 'ptower, ~techlevel.medium', 'hnest': 'hsig, ~techlevel.medium',
 'plab': 'pmotor, ptower, ~techlevel.high', 'hfarm': 'hchop, hsig, ~techlevel.high',
 'puplink': 'plab, ~techlevel.unrestricted', 'hnode': 'hfarm, ~techlevel.unrestricted',
 'pturret': 'pbar, ~techlevel.medium', 'hturret': 'hsafe, ~techlevel.medium',
 'paa': 'ptower, ~techlevel.medium', 'hsam': 'hsig, ~techlevel.medium',
 'riot': '~pbar, ~techlevel.infonly', 'peng': '~pbar, ~techlevel.infonly',
 'hkr': '~hsafe, ~techlevel.infonly', 'cyb': '~hsafe, ~techlevel.infonly', 'heng': '~hsafe, ~techlevel.infonly',
 'intc': '~pmotor, ~techlevel.low', 'papc': '~pmotor, ~techlevel.low', 'ptruck': '~pmotor, ~techlevel.infonly',
 'swat': '~pmotor, ptower, ~techlevel.medium', 'rmech': '~pmotor, plab, ~techlevel.high', 'pmcv': '~pmotor, ptower, ~techlevel.medium',
 'bike': '~hchop, ~techlevel.low', 'hcar': '~hchop, ~techlevel.low', 'hvan': '~hchop, ~techlevel.infonly',
 'spider': '~hchop, hsig, ~techlevel.medium', 'hmcv': '~hchop, hsig, ~techlevel.medium',
 'pdrone': '~phpad, plab, ~techlevel.high', 'gdrone': '~hnest, ~techlevel.medium',
}

TURRETED = {'intc','swat','rmech','hcar','spider','bike','pturret','hturret','paa','hsam'}
HIDE_TURRET = {'bike'}   # logical turret, drawn as part of the body
