"""Version 28, applied on top of ExtendedEdition_v27.big.

  A second heroes-only map, "Hero Quest Forlindon" (5 players), made from Forlindon the same way
  as Hero Quest was made from Lebennin. The build ban (map.ini) is taken from the first Hero Quest map.
  Forlindon has few lairs and plots, so guards also stand at the map's own choke points and animal spots
  (places known to be on walkable ground).

Usage: python3 -I stage28.py <v27.big> <v28.big>
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bfmemap
import big
import refpack

SRC, DST = sys.argv[1], sys.argv[2]
SRC_MAP, NEW_MAP, LABEL = 'map mp forlindon', 'map mp hero quest forlindon', 'MAPMPHeroQuestForlindon'
OLD_HQ = 'map mp hero quest'
CREEPS, NEUTRAL = 'PlyrCreeps/teamPlyrCreeps', '/team'
repl = {}


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


_, ents = big.read_index(SRC)
objects = set()
for n, off, size in ents:
    if n.lower().startswith('data\\ini\\') and n.lower().endswith('.ini'):
        objects.update(re.findall(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)', big.read_file(SRC, n).decode('latin-1')))

m = bfmemap.Map(refpack.decompress(big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}.map')))
starts = [(o['x'], o['y']) for o in m.objects
          if 'Waypoint' in o['name'] and any(k == 'waypointName' and re.fullmatch(r'Player_\d_Start', str(v)) for k, _, v in o['props'])]
assert len(starts) == 5
template = next(o for o in m.objects if o['name'] == 'WargLair')
placed = []


def dist(x, y):
    return min(math.hypot(x - sx, y - sy) for sx, sy in starts)


def place(name, x, y, owner=CREEPS, angle=0.0):
    assert name in objects, 'unknown object ' + name
    props = [list(q) for q in template['props']]
    for q in props:
        if q[0] == 'originalOwner':
            q[2] = owner
        elif q[0] == 'uniqueID':
            q[2] = f'{name} HQF{len(placed) + 1}'
        elif q[0] == 'objectLayer':
            q[2] = 'Hero Quest'
    placed.append(name)
    m.objects.append({'ver': template['ver'], 'x': float(x), 'y': float(y), 'z': 0.0, 'angle': angle, 'flags': 0, 'name': name, 'props': props})


def ring(x, y, names, radius, phase=0.0):
    for i, name in enumerate(names):
        ang = phase + 2 * math.pi * i / len(names)
        place(name, x + radius * math.cos(ang), y + radius * math.sin(ang), angle=ang)


def loot(x, y, chests):
    for i, name in enumerate(chests):
        place(name, x + 30 * (i - (len(chests) - 1) / 2), y - 45, owner=NEUTRAL)


def at(name, tx, ty):
    return min(((o['x'], o['y']) for o in m.objects if o['name'] == name), key=lambda a: math.hypot(a[0] - tx, a[1] - ty))


BIG, LEVEL = 'TreasureChest5000', 'TreasureChestLevelUpMedium'
SITES = [
    ('Sauron', at('WargLair', 303, 2288),
     ['MordorWitchKingNew', 'MordorNazgulOnFoot2', 'MordorNazgulOnFoot3', 'MordorMountainTroll', 'MordorMountainTroll'], 170,
     'MordorSauronNew', [BIG, BIG, BIG, LEVEL, LEVEL]),
    ('Balrog', at('WargLair', 2182, 710),
     ['GoblinFighterHorde', 'GoblinFighterHorde', 'MordorCaveTroll'], 170, 'MordorBalrogHero', [BIG, BIG, LEVEL]),
    ('Galadriel', at('WargLair', 2133, 3830),
     ['RohanElvenWarriorHorde', 'RohanElvenWarriorHorde', 'RohanEntFir', 'RohanEntFir'], 170, 'ElvenGaladrielHero', [BIG, BIG, LEVEL]),
    ('Shelob', at('WargLair', 3154, 1841),
     ['GiantSpider', 'GiantSpider', 'GiantSpider', 'GiantSpider'], 140, 'MordorShelob', [BIG, LEVEL]),
    ('Troll King', at('WargLair', 3159, 2998),
     ['MordorMountainTroll', 'MordorMountainTroll', 'MordorCaveTroll', 'MordorCaveTroll'], 150, 'MordorDrummerTroll', [BIG]),
    ('Mumakil', at('EconomyPlotFlagMuliplayer', 517, 1914),
     ['MordorMumakil', 'MordorHaradrimHorde', 'MordorHaradrimHorde'], 160, 'MordorMumakil', [BIG]),
]
used = []
for title, (x, y), guards, radius, lord, chests in SITES:
    ring(x, y, guards, radius, phase=0.6)
    place(lord, x - 55, y + 55)
    loot(x, y, chests)
    used.append((x, y))
assert len(set(used)) == len(SITES)

for sx, sy in starts:
    place('TreasureChest1000', sx + 110, sy, owner=NEUTRAL)
    place('TreasureChest1000', sx - 110, sy, owner=NEUTRAL)

TIER2 = ['DolGuldurWargHorde', 'IsengardFighterHorde', 'MordorHaradrimHorde']
stats = {'named': len(SITES), 't1': 0, 't2': 0, 't3': 0}
plots = [(o['x'], o['y']) for o in m.objects if o['name'] == 'EconomyPlotFlagMuliplayer' and (o['x'], o['y']) not in used]
spots = [(o['x'], o['y']) for o in m.objects if o['name'] in ('ChokePoint', 'Boar', 'Bear', 'ElkMale', 'ElkFemale')]
SPACING = 330
cands = [(1, p) for p in plots] + [(0, p) for p in sorted(spots, key=lambda p: -dist(*p))]
i = 0
for is_plot, (x, y) in cands:
    d = dist(x, y)
    if d < 550 or any(math.hypot(x - ux, y - uy) < SPACING for ux, uy in used):
        continue
    if not (60 < x < 4440 and 60 < y < 4440):
        continue
    used.append((x, y))
    i += 1
    if is_plot or d >= 1300:
        stats['t3'] += 1
        ring(x, y, ['MordorCaveTroll', 'MordorCaveTroll', 'MordorMountainTroll', 'GundabadFighterHorde'], 150 if is_plot else 90, phase=i)
        loot(x, y, [BIG])
    elif d >= 900:
        stats['t2'] += 1
        ring(x, y, [TIER2[i % 3], 'GiantSpider', 'GiantSpider'], 90, phase=i)
        loot(x, y, ['TreasureChest1000'])
    else:
        stats['t1'] += 1
        ring(x, y, ['GoblinFighterHorde'] + (['MordorGoblinArcherHorde'] if i % 2 else []), 80, phase=i)
        loot(x, y, ['TreasureChest500'])

new_raw = m.to_bytes()
again = bfmemap.Map(new_raw)
assert len(again.objects) == len(m.objects) and again.to_bytes() == new_raw
new_map = refpack.compress_stored(new_raw)
assert refpack.decompress(new_map) == new_raw

# map.ini: Forlindon's own block first, then the build ban from the first Hero Quest map
own_ini = big.read_file(SRC, f'Maps\\{SRC_MAP}\\map.ini').decode('latin-1').rstrip()
ban = big.read_file(SRC, f'Maps\\{OLD_HQ}\\map.ini').decode('latin-1')
assert '999999' not in ban and 'EmptyCommandSet' in ban
map_ini = (own_ini + '\r\n\r\n' + ban).encode('latin-1')


def esc(s, wide=False):
    out = ''
    for ch in s:
        out += ch if ch.isascii() and ch.isalnum() else '_%02X' % ord(ch)
        if wide:
            out += '_00'
    return out


def crc(data):
    c = 0
    for x in data:
        c = ((c << 1) | (c >> 31)) & 0xFFFFFFFF
        c = (c + x) & 0xFFFFFFFF
    return c


KEY = 'Maps\\mapcache.ini'
mc = big.read_file(SRC, KEY).decode('latin-1')
e = '\r\n' if '\r\n' in mc else '\n'
a = mc.index('MapCache ' + esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'))
b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
entry = mc[a:b].replace(esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'), esc(f'maps\\{NEW_MAP}\\{NEW_MAP}.map'), 1)
entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), entry)
entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
entry = sub(r'(displayName\s*=\s*)\S+', lambda q: q.group(1) + esc('$Map:' + LABEL, wide=True), entry)
entry = sub(r'(description\s*=\s*)\S+', lambda q: q.group(1) + esc('Map:' + LABEL + '/Desc', wide=True), entry)
repl[KEY.lower()] = (mc.rstrip() + e + e + entry + e).encode('latin-1')

KEY = 'data\\lotr.str'
s = big.read_file(SRC, KEY).decode('latin-1')
e = '\r\n' if '\r\n' in s else '\n'
assert 'Map:' + LABEL not in s
desc = ('Heroes only: nothing can be built. Buy heroes in your keep, win gold from treasure chests. '
        '\\n 1. Goblins and wargs guard the roads and passes. '
        '\\n 2. Trolls hold the settlements. '
        '\\n 3. Shelob and the Troll King wait in the east, the Mumakil herd in the west. '
        '\\n 4. The Balrog is in the south, Galadriel in the north. '
        '\\n 5. Sauron stands on the western edge with the Witch-king and two Nazgul. '
        '\\n Number of Players: 5')
repl[KEY.lower()] = (s.rstrip() + e + e + e.join(['Map:' + LABEL, '"Hero Quest Forlindon"', 'END', '', 'Map:' + LABEL + '/Desc', '"' + desc + '"', 'END', '']) + e).encode('latin-1')

extra = {f'Maps\\{NEW_MAP}\\{NEW_MAP}.map': new_map, f'Maps\\{NEW_MAP}\\map.ini': map_ini}
for suffix in ('.wak', '_art.tga', '_pic.tga'):
    extra[f'Maps\\{NEW_MAP}\\{NEW_MAP}{suffix}'] = big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}{suffix}')
n = big.rebuild(SRC, DST, repl, extra)
print('written', DST, n, 'entries;', len(repl), 'files changed,', len(extra), 'added')
print('places', stats, '| objects added', len(placed))
for title, (x, y), *_ in SITES:
    print('  %-10s at %4d, %4d  from nearest camp %4d' % (title, x, y, dist(x, y)))
print('guard posts:', ' '.join('%d,%d' % p for p in used[len(SITES):]))
print('check', big.check(DST, len(ents) + len(extra)))
