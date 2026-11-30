"""Version 20, applied on top of ExtendedEdition_v19.big: a new skirmish map "Hero Quest".

  A copy of the six-player map Lebennin where
    - nothing can be built on any plot, so each side only has the heroes from its keep;
    - guards owned by the map's creep player stand at every lair, settlement and expansion point,
      in three tiers that grow stronger with the distance from the start positions;
    - every guarded point holds a treasure chest, bigger for stronger guards.

Usage: python3 -I stage20.py <dir with text files extracted from v19> <v19.big> <v20.big>
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bfmemap
import big
import refpack

BASE, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
SRC_MAP = 'map mp lebennin'
NEW_MAP = 'map mp hero quest'
LABEL = 'MAPMPHeroQuest'
CREEPS = 'PlyrCreeps/teamPlyrCreeps'


def rd(p):
    return open(os.path.join(BASE, p), 'rb').read().decode('latin-1')


# ---------------------------------------------------------------- the map itself
m = bfmemap.Map(refpack.decompress(big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}.map')))
starts = [(o['x'], o['y']) for o in m.objects
          if 'Waypoint' in o['name'] and any(k == 'waypointName' and re.fullmatch(r'Player_\d_Start', str(v)) for k, _, v in o['props'])]
assert len(starts) == 6, starts
ANCHOR_TYPES = ('MoriarGoblinLair', 'WargLair', 'CaveTrollLair', 'EconomyPlotFlagMuliplayer', 'ExpansionFlag')
anchors = sorted((min(math.hypot(o['x'] - sx, o['y'] - sy) for sx, sy in starts), o['x'], o['y'], o['name'])
                 for o in m.objects if o['name'] in ANCHOR_TYPES)
template = next(o for o in m.objects if o['name'] == 'MoriarGoblinLair')
counter = [0]


def place(name, x, y, owner, angle=0.0):
    counter[0] += 1
    props = [list(p) for p in template['props']]
    for p in props:
        if p[0] == 'originalOwner':
            p[2] = owner
        elif p[0] == 'uniqueID':
            p[2] = f'{name} HQ{counter[0]}'
        elif p[0] == 'objectLayer':
            p[2] = 'Hero Quest'
        elif p[0] == 'objectTargetable':
            p[2] = False
    m.objects.append({'ver': template['ver'], 'x': float(x), 'y': float(y), 'z': 0.0, 'angle': angle, 'flags': 0, 'name': name, 'props': props})


def ring(x, y, names, radius, owner=CREEPS, phase=0.0):
    for i, name in enumerate(names):
        a = phase + 2 * math.pi * i / len(names)
        place(name, x + radius * math.cos(a), y + radius * math.sin(a), owner, angle=a)


TIER2_HORDES = ['DolGuldurWargHorde', 'IsengardFighterHorde', 'MordorHaradrimHorde']
stats = {'skipped': 0, 't1': 0, 't2': 0, 't3': 0}
far = [a for a in anchors if a[0] > 1300]
bosses = {(a[1], a[2]): b for a, b in zip(far[-2:], ('MordorShelob', 'MordorMumakil'))}
for i, (d, x, y, kind) in enumerate(anchors):
    if d < 600:                      # too close to a player's camp: leave it empty
        stats['skipped'] += 1
    elif d < 950:                    # tier 1: goblins
        stats['t1'] += 1
        ring(x, y, ['GoblinFighterHorde'] + (['MordorGoblinArcherHorde'] if i % 2 else []), 120, phase=i)
        place('TreasureChest500', x + 40, y - 40, '/team')
    elif d < 1300:                   # tier 2: wargs, uruks or Haradrim, and spiders
        stats['t2'] += 1
        ring(x, y, [TIER2_HORDES[i % 3], 'GiantSpider', 'GiantSpider'], 130, phase=i)
        place('TreasureChest1000', x + 40, y - 40, '/team')
    else:                            # tier 3: trolls and Gundabad orcs; the two farthest points hold a boss
        stats['t3'] += 1
        ring(x, y, ['MordorCaveTroll', 'MordorCaveTroll', 'MordorMountainTroll', 'GundabadFighterHorde'], 150, phase=i)
        place('TreasureChest5000', x + 40, y - 40, '/team')
        if (x, y) in bosses:
            place(bosses[(x, y)], x - 60, y + 60, CREEPS)
            place('TreasureChestLevelUpMedium', x - 40, y - 40, '/team')
new_raw = m.to_bytes()
check = bfmemap.Map(new_raw)
assert len(check.objects) == len(m.objects) and check.to_bytes() == new_raw
new_map = refpack.compress_stored(new_raw)
assert refpack.decompress(new_map) == new_raw

# ---------------------------------------------------------------- map.ini: nothing can be built, heroes only
objects = {}
for root, _, files in os.walk(os.path.join(BASE, 'data/ini/object')):
    for f in files:
        if f.lower().endswith('.ini'):
            t = open(os.path.join(root, f), 'rb').read().decode('latin-1').replace('\r', '')
            for mm in re.finditer(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)[^\n]*\n(.*?)^End[ \t]*$', t, re.S):
                objects[mm.group(1)] = mm.group(2)
KEEP = {'CampFlagCommandSet', 'CastleFlagCommandSet', 'OutpostFlagCommandSet'}      # claiming camps and outposts stays possible
blank = set()
for name, body in objects.items():
    ko = re.search(r'(?m)^\s*KindOf\s*=\s*(.*)$', body)
    if ko and 'BASE_FOUNDATION' in ko.group(1).split():
        blank.update(re.findall(r'(?m)^\s*CommandSet\s*=\s*(\S+)', body))
blank -= KEEP
cs_text = rd('data/ini/commandset.ini')
blank = sorted(b for b in blank if re.search(r'(?m)^CommandSet ' + re.escape(b) + r'[ \t]*\r?$', cs_text))
assert len(blank) > 20 and 'MordorFoundationCommandSet' in blank and 'GondorFoundationCommandSet' in blank, blank
ini = ['; Hero Quest: no buildings at all, every side fights with the heroes from its keep.',
       '; Guards and treasure are placed in the map file itself.', '']
for b in blank:
    ini += ['CommandSet ' + b, 'End', '']
map_ini = '\r\n'.join(ini).encode('latin-1')


# ---------------------------------------------------------------- registration: map cache and strings
def esc(s, wide=False):
    out = ''
    for ch in s:
        out += ch if ch.isascii() and ch.isalnum() else '_%02X' % ord(ch)
        if wide:
            out += '_00'
    return out


def crc(b):
    c = 0
    for x in b:
        c = ((c << 1) | (c >> 31)) & 0xFFFFFFFF
        c = (c + x) & 0xFFFFFFFF
    return c


mc = big.read_file(SRC, 'Maps\\mapcache.ini').decode('latin-1')
e = '\r\n' if '\r\n' in mc else '\n'
a = mc.index('MapCache ' + esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'))
b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
entry = mc[a:b]
entry = entry.replace(esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'), esc(f'maps\\{NEW_MAP}\\{NEW_MAP}.map'), 1)
entry, k1 = re.subn(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), entry)
entry, k2 = re.subn(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
entry, k3 = re.subn(r'(displayName\s*=\s*)\S+', lambda q: q.group(1) + esc('$Map:' + LABEL, wide=True), entry)
entry, k4 = re.subn(r'(description\s*=\s*)\S+', lambda q: q.group(1) + esc('Map:' + LABEL + '/Desc', wide=True), entry)
assert (k1, k2, k3, k4) == (1, 1, 1, 1)
new_cache = (mc.rstrip() + e + e + entry + e).encode('latin-1')

s = rd('data/lotr.str')
e = '\r\n' if '\r\n' in s else '\n'
desc = ('Heroes only. Nothing can be built: buy heroes in your keep and explore. \\n Goblins guard the lands near the camps, '
        'wargs, Uruks and spiders hold the middle, trolls and two great beasts wait far away. \\n Every guarded place hides treasure. '
        '\\n Number of Players: 6')
new_str = (s.rstrip() + e + e + e.join(['Map:' + LABEL, '"Hero Quest"', 'END', '', 'Map:' + LABEL + '/Desc', '"' + desc + '"', 'END', '']) + e).encode('latin-1')

extra = {f'Maps\\{NEW_MAP}\\{NEW_MAP}.map': new_map, f'Maps\\{NEW_MAP}\\map.ini': map_ini}
try:
    extra[f'Maps\\{NEW_MAP}\\{NEW_MAP}.wak'] = big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}.wak')
except StopIteration:
    pass
n = big.rebuild(SRC, DST, {'maps\\mapcache.ini': new_cache, 'data\\lotr.str': new_str}, extra)
print('written', DST, n, 'entries')
print('anchors', stats, '| objects added', counter[0], '| map bytes', len(new_map), '| command sets blanked', len(blank))
print('check', big.check(DST, 3767 + len(extra)))
