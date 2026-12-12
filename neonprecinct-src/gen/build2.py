#!/usr/bin/env python3
"""mod.yaml and cursors for Neon Precinct."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
import miniyaml as M
from spec import *

ra_mod = open(RA + '/mod.yaml').read()
# reuse the RA ChromeLayout list (common + our copies of the RA layouts)
cl = re.search(r'ChromeLayout:\n((?:\t[^\n]*\n)+)', ra_mod).group(1).replace('ra|chrome/', 'neonprecinct|chrome/')
hk = re.search(r'Hotkeys:\n((?:\t[^\n]*\n)+)', ra_mod).group(1).replace('ra|hotkeys.yaml', 'neonprecinct|hotkeys.yaml')
speeds = re.search(r'GameSpeeds:\n((?:\t[^\n]*\n)+)', ra_mod).group(1)
fonts = re.search(r'Fonts:\n((?:\t[^\n]*\n)+)', ra_mod).group(1).replace('ra|ZoodRangmah.ttf', 'common|FreeSansBold.ttf')

mod = '''Metadata:
	Title: mod-title
	Version: {DEV_VERSION}
	Website: https://www.openra.net
	WindowTitle: mod-windowtitle

PackageFormats:

FileSystem: DefaultFileSystem
	Packages:
		^EngineDir
		$neonprecinct: neonprecinct
		^EngineDir|mods/common: common
		common|scripts
		neonprecinct|bits
		neonprecinct|uibits
		neonprecinct|audio/sfx
		neonprecinct|audio/music

MapFolders:
	neonprecinct|maps: System
	~^SupportDir|maps/neonprecinct/{DEV_VERSION}: User

Rules:
	neonprecinct|rules/palettes.yaml
	neonprecinct|rules/defaults.yaml
	neonprecinct|rules/player.yaml
	neonprecinct|rules/ai.yaml
	neonprecinct|rules/world.yaml
	neonprecinct|rules/structures.yaml
	neonprecinct|rules/units.yaml
	neonprecinct|rules/husks.yaml
	neonprecinct|rules/misc.yaml

Sequences:
	neonprecinct|sequences/units.yaml
	neonprecinct|sequences/effects.yaml

TileSets:
	neonprecinct|tilesets/city.yaml

Cursors:
	neonprecinct|cursors.yaml

Chrome:
	neonprecinct|chrome.yaml

Assemblies: OpenRA.Mods.Common.dll, OpenRA.Mods.Cnc.dll

ChromeLayout:
''' + cl + '''
FluentMessages:
	common|fluent/common.ftl
	common|fluent/chrome.ftl
	common|fluent/ingame-debug.ftl
	common|fluent/hotkeys.ftl
	common|fluent/rules.ftl
	neonprecinct|fluent/neon.ftl
	neonprecinct|fluent/chrome.ftl
	neonprecinct|fluent/hotkeys.ftl
	neonprecinct|fluent/rules.ftl

AllowUnusedFluentMessagesInExternalPackages: false

Weapons:
	neonprecinct|weapons/weapons.yaml

Voices:
	neonprecinct|audio/voices.yaml

Notifications:
	neonprecinct|audio/notifications.yaml

Music:
	neonprecinct|audio/music.yaml

Hotkeys:
''' + hk + '''
LoadScreen: LogoStripeLoadScreen
	Image: neonprecinct|uibits/loadscreen.png
	Image2x: neonprecinct|uibits/loadscreen-2x.png
	Image3x: neonprecinct|uibits/loadscreen-3x.png

ServerTraits:
	LobbyCommands
	SkirmishLogic
	PlayerPinger
	MasterServerPinger

ChromeMetrics:
	common|metrics.yaml
	neonprecinct|metrics.yaml

Fonts:
''' + fonts + '''
MapGrid:
	Type: RectangularIsometric
	MaximumTerrainHeight: 0
	SubCellOffsets: 0,0,0, -362,0,0, 0,362,0, 362,0,0
	DefaultSubCell: 2

DefaultOrderGenerator: UnitOrderGenerator

SupportsMapsFrom: neonprecinct

SoundFormats: Wav, Ogg

SpriteFormats: PngSheet

VideoFormats:

TerrainFormat: DefaultTerrain

SpriteSequenceFormat: DefaultSpriteSequence

AssetBrowser:
	SpriteExtensions: .png
	AudioExtensions: .wav, .ogg

GameSpeeds:
''' + speeds
open(os.path.join(OUT, 'mod.yaml'), 'w').write(mod)

# cursors: RA cursor names mapped onto our cursor sheet frames
ra_c = M.load(RA + '/cursors.yaml')
names = []
for sheet in ra_c.get('Cursors').children:
    for c in sheet.children: names.append(c.key)
FR = dict(default=0, t=1, tr=2, r=3, br=4, b=5, bl=6, l=7, tl=8, select=9, move=10, attack=11, enter=12, deploy=13, sell=14,
          repair=15, power=16, capture=17, nuke=18, blocked=19, ability=20, guard=21)
def frame(n):
    k = n.lower()
    if k.startswith('scroll-'):
        d = k.split('-')[1]; return FR.get(d, 1), True
    if 'blocked' in k or k.startswith('no') or 'invalid' in k: return FR['blocked'], False
    for key in ('sell', 'repair', 'power', 'nuke', 'deploy', 'enter', 'capture', 'attack', 'move', 'select', 'guard', 'ability'):
        if key in k: return FR[key], False
    if 'c4' in k or 'goldwrench' in k: return FR['enter'], False
    if 'chrono' in k or 'ioncannon' in k or 'sweep' in k or 'harvest' in k: return FR['ability'], False
    return FR['default'], False
lines = ['Cursors:', '\tcursors.png: cursor']
for n in dict.fromkeys(names):
    f, scroll = frame(n)
    lines.append('\t\t%s:' % n)
    lines.append('\t\t\tStart: %d' % f)
    if n == 'default':
        lines.append('\t\t\tX: -12'); lines.append('\t\t\tY: -12')
open(os.path.join(OUT, 'cursors.yaml'), 'w').write('\n'.join(lines) + '\n')
print('mod.yaml + cursors written;', len(set(names)), 'cursors')
