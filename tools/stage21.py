"""Version 21, built on top of ExtendedEdition_v19.big (it replaces version 20).

  1. Eagles now hurt heroes. The original swoop weapon carries 'DamageScalar = 0.0 ANY +HERO', i.e. no damage
     to heroes at all, and the claws are only used against monsters. The scalar now exempts porters only.
     Hero eagles no longer grab enemies (they would lift and drop enemy heroes); they keep carrying allies.
  2. The map "Hero Quest" (a copy of Lebennin) rebuilt as a staged adventure:
       stage 1  goblins near the camps
       stage 2  wargs, Uruk-hai or Haradrim, giant spiders
       stage 3  trolls and Gundabad orcs
       named places: Shelob's nest, the Mumakil herd, the Troll King,
                     the Balrog (west), Galadriel (east), Sauron with the Witch-king and Nazgul (centre)
     Nothing can be built on this map; every guarded place holds treasure, bigger for stronger guards.

Usage: python3 -I stage21.py <dir with text files extracted from v19> <v19.big> <v21.big>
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
SRC_MAP, NEW_MAP, LABEL = 'map mp lebennin', 'map mp hero quest', 'MAPMPHeroQuest'
CREEPS, NEUTRAL = 'PlyrCreeps/teamPlyrCreeps', '/team'
repl = {}


def rd(p):
    return open(os.path.join(BASE, p), 'rb').read().decode('latin-1')


def put(p, t):
    repl[p.replace('/', '\\').lower()] = t.encode('latin-1')


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


# ================================================================ 1. eagles
p = 'data/ini/weapon.ini'
t = rd(p)
a = t.index('Weapon EagleGrabAttack')
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
put(p, t[:a] + sub(r'(DamageScalar\s*=\s*0\.0 ANY) \+HERO \+PORTER', r'\1 +PORTER', t[a:b]) + t[b:])

p = 'data/ini/object/goodfaction/units/gondor/gwaihir.ini'
t = rd(p)
for i in (1, 2, 3):
    m = re.search(rf'(?m)^ChildObject GondorGwaihirHero{i} GondorGwaihir[ \t]*\r?$', t)
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
    blk = sub(r'(?m)^(\s*AllowEnemiesInside\s*=\s*)Yes', r'\1No', t[m.start():end])
    blk = sub(r'(?m)^(\s*AllowNeutralInside\s*=\s*)Yes', r'\1No', blk)
    t = t[:m.start()] + blk + t[end:]
put(p, t)

# ================================================================ 2. the map
objects = {}      # every object the mod defines; treasure chests live outside the object folder
for root, _, files in os.walk(os.path.join(BASE, 'data/ini')):
    for f in files:
        if f.lower().endswith('.ini'):
            tt = open(os.path.join(root, f), 'rb').read().decode('latin-1').replace('\r', '')
            for mm in re.finditer(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)[^\n]*\n(.*?)^End[ \t]*$', tt, re.S):
                objects[mm.group(1)] = mm.group(2)

m = bfmemap.Map(refpack.decompress(big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}.map')))
starts = [(o['x'], o['y']) for o in m.objects
          if 'Waypoint' in o['name'] and any(k == 'waypointName' and re.fullmatch(r'Player_\d_Start', str(v)) for k, _, v in o['props'])]
assert len(starts) == 6
ANCHOR_TYPES = ('MoriarGoblinLair', 'WargLair', 'CaveTrollLair', 'EconomyPlotFlagMuliplayer', 'ExpansionFlag')
anchors = [(o['x'], o['y'], o['name']) for o in m.objects if o['name'] in ANCHOR_TYPES]
template = next(o for o in m.objects if o['name'] == 'MoriarGoblinLair')
placed = []


def place(name, x, y, owner=CREEPS, angle=0.0):
    assert name in objects, 'unknown object ' + name
    props = [list(q) for q in template['props']]
    for q in props:
        if q[0] == 'originalOwner':
            q[2] = owner
        elif q[0] == 'uniqueID':
            q[2] = f'{name} HQ{len(placed) + 1}'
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


def nearest(tx, ty, kinds):
    return min((a for a in anchors if a[2] in kinds), key=lambda a: math.hypot(a[0] - tx, a[1] - ty))


# named places: (title, anchor, guards on a ring, ring radius, lord placed in the middle, treasure)
BIG, LEVEL = 'TreasureChest5000', 'TreasureChestLevelUpMedium'
SITES = [
    ('Sauron', nearest(2192, 2246, ('CaveTrollLair',)),
     ['MordorWitchKingNew', 'MordorNazgulOnFoot2', 'MordorNazgulOnFoot3', 'MordorMountainTroll', 'MordorMountainTroll'], 170,
     'MordorSauronNew', [BIG, BIG, BIG, LEVEL, LEVEL]),
    ('Troll King', nearest(1610, 2425, ('CaveTrollLair',)),
     ['MordorMountainTroll', 'MordorMountainTroll', 'MordorCaveTroll', 'MordorCaveTroll'], 150, 'MordorDrummerTroll', [BIG]),
    ('Balrog', nearest(937, 2722, ('ExpansionFlag',)),
     ['GoblinFighterHorde', 'GoblinFighterHorde', 'MordorCaveTroll'], 170, 'MordorBalrogHero', [BIG, BIG, LEVEL]),
    ('Galadriel', nearest(3228, 2017, ('ExpansionFlag',)),
     ['RohanElvenWarriorHorde', 'RohanElvenWarriorHorde', 'RohanEntFir', 'RohanEntFir'], 170, 'ElvenGaladrielHero', [BIG, BIG, LEVEL]),
    ('Shelob', nearest(2009, 3092, ('MoriarGoblinLair',)),
     ['GiantSpider', 'GiantSpider', 'GiantSpider', 'GiantSpider'], 140, 'MordorShelob', [BIG, LEVEL]),
    ('Mumakil', nearest(2327, 1642, ('MoriarGoblinLair',)),
     ['MordorMumakil', 'MordorHaradrimHorde', 'MordorHaradrimHorde'], 160, 'MordorMumakil', [BIG]),
]
special = {s[1] for s in SITES}
assert len(special) == len(SITES)
for title, (x, y, kind), guards, radius, lord, chests in SITES:
    ring(x, y, guards, radius, phase=0.6)
    place(lord, x - 55, y + 55)
    loot(x, y, chests)

TIER2 = ['DolGuldurWargHorde', 'IsengardFighterHorde', 'MordorHaradrimHorde']
# A chest beside every camp: a first reward, and an immediate sign that the placed objects are loaded at all.
for sx, sy in starts:
    place('TreasureChest1000', sx + 110, sy, owner=NEUTRAL)
    place('TreasureChest1000', sx - 110, sy, owner=NEUTRAL)
stats = {'named': len(SITES), 'skipped': 0, 't1': 0, 't2': 0, 't3': 0}
rest = sorted((min(math.hypot(x - sx, y - sy) for sx, sy in starts), x, y) for x, y, kind in anchors if (x, y, kind) not in special)
for i, (d, x, y) in enumerate(rest):
    if d < 600:                      # next to a player's camp: left empty so nobody is attacked at once
        stats['skipped'] += 1
    elif d < 950:
        stats['t1'] += 1
        ring(x, y, ['GoblinFighterHorde'] + (['MordorGoblinArcherHorde'] if i % 2 else []), 120, phase=i)
        loot(x, y, ['TreasureChest500'])
    elif d < 1300:
        stats['t2'] += 1
        ring(x, y, [TIER2[i % 3], 'GiantSpider', 'GiantSpider'], 130, phase=i)
        loot(x, y, ['TreasureChest1000'])
    else:
        stats['t3'] += 1
        ring(x, y, ['MordorCaveTroll', 'MordorCaveTroll', 'MordorMountainTroll', 'GundabadFighterHorde'], 150, phase=i)
        loot(x, y, [BIG])
new_raw = m.to_bytes()
again = bfmemap.Map(new_raw)
assert len(again.objects) == len(m.objects) and again.to_bytes() == new_raw
new_map = refpack.compress_stored(new_raw)
assert refpack.decompress(new_map) == new_raw

# ---------------------------------------------------------------- map.ini: nothing can be built, heroes only
# A map.ini block is merged into the existing definition, so an empty 'CommandSet X ... End' changes nothing
# (that is why version 21 still allowed building). Instead every build plot is pointed at the game's own
# EmptyCommandSet and loses the modules that would swap its menu back; as a second lock, for the AI,
# every building that those menus offered gets a price nobody can pay.
KEEP = {'CampFlagCommandSet', 'CastleFlagCommandSet', 'OutpostFlagCommandSet'}      # claiming camps and outposts stays possible
cs_text = rd('data/ini/commandset.ini').replace('\r', '')
cb_text = rd('data/ini/commandbutton.ini').replace('\r', '')
assert re.search(r'(?m)^CommandSet EmptyCommandSet[ \t]*\nEnd', cs_text)
sets = {mm.group(1): re.findall(r'=\s*(Command_\w+)', mm.group(2))
        for mm in re.finditer(r'(?m)^CommandSet[ \t]+(\S+)[ \t]*\n(.*?)^End', cs_text, re.S)}
buttons = {mm.group(1): mm.group(2) for mm in re.finditer(r'(?m)^CommandButton[ \t]+(\S+)[ \t]*\n(.*?)^End', cb_text, re.S)}
plots, locked = [], set()
for name, body in sorted(objects.items()):
    ko = re.search(r'(?m)^\s*KindOf\s*=\s*(.*)$', body)
    if not (ko and 'BASE_FOUNDATION' in ko.group(1).split()):
        continue
    own = re.findall(r'(?m)^\s*CommandSet\s*=\s*(\S+)', body)
    if not own or set(own) & KEEP:
        continue
    tags = re.findall(r'(?m)^\s*Behavior\s*=\s*CommandSetUpgrade\s+(\S+)', body)
    plots.append((name, tags))
    for c in own:
        for btn in sets.get(c, []):
            bb = buttons.get(btn, '')
            if re.search(r'Command\s*=\s*(FOUNDATION_CONSTRUCT|CASTLE_UNPACK_EXPLICIT_OBJECT|CASTLE_UNPACK)\b', bb):
                locked.update(re.findall(r'(?m)^\s*Object\s*=\s*(\S+)', bb))
locked = sorted(o for o in locked if o in objects)
assert len(plots) > 20 and len(locked) > 30, (len(plots), len(locked))
assert any(n == 'MordorBuildingFoundation' for n, _ in plots) and 'GondorFarm' in locked, locked
ini = ['; Hero Quest: no buildings at all, every side fights with the heroes from its keep.',
       '; Guards, lords and treasure are placed in the map file itself.', '',
       '; --- build plots: empty menu, and no module may swap it back', '']
for name, tags in plots:
    ini += ['Object ' + name, '  CommandSet = EmptyCommandSet'] + ['  RemoveModule ' + tg for tg in tags] + ['End', '']
ini += ['; --- buildings: priced out of reach (this is what stops the computer players)', '']
for name in locked:
    ini += ['Object ' + name, '  BuildCost = 30000', 'End', '']
blank = plots
map_ini = '\r\n'.join(ini).encode('latin-1')


# ---------------------------------------------------------------- registration: map cache and strings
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


mc = big.read_file(SRC, 'Maps\\mapcache.ini').decode('latin-1')
e = '\r\n' if '\r\n' in mc else '\n'
a = mc.index('MapCache ' + esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'))
b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
entry = mc[a:b].replace(esc(f'maps\\{SRC_MAP}\\{SRC_MAP}.map'), esc(f'maps\\{NEW_MAP}\\{NEW_MAP}.map'), 1)
entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), entry)
entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
entry = sub(r'(displayName\s*=\s*)\S+', lambda q: q.group(1) + esc('$Map:' + LABEL, wide=True), entry)
entry = sub(r'(description\s*=\s*)\S+', lambda q: q.group(1) + esc('Map:' + LABEL + '/Desc', wide=True), entry)
put('Maps/mapcache.ini', mc.rstrip() + e + e + entry + e)

s = rd('data/lotr.str')
e = '\r\n' if '\r\n' in s else '\n'
desc = ('Heroes only: nothing can be built. Buy heroes in your keep, win gold from treasure chests. '
        '\\n 1. Clear the goblins around the camps. '
        '\\n 2. Hunt wargs, Uruk-hai, Haradrim and spiders in the middle lands. '
        '\\n 3. Break the troll camps. '
        '\\n 4. Slay Shelob in the north, the Mumakil herd in the south and the Troll King. '
        '\\n 5. Face the Balrog in the west and Galadriel in the east. '
        '\\n 6. Sauron waits in the centre with the Witch-king and two Nazgul. '
        '\\n Number of Players: 6')
put('data/lotr.str', s.rstrip() + e + e + e.join(['Map:' + LABEL, '"Hero Quest"', 'END', '', 'Map:' + LABEL + '/Desc', '"' + desc + '"', 'END', '']) + e)

extra = {f'Maps\\{NEW_MAP}\\{NEW_MAP}.map': new_map, f'Maps\\{NEW_MAP}\\map.ini': map_ini,
         f'Maps\\{NEW_MAP}\\{NEW_MAP}.wak': big.read_file(SRC, f'Maps\\{SRC_MAP}\\{SRC_MAP}.wak')}
n = big.rebuild(SRC, DST, repl, extra)
print('written', DST, n, 'entries;', len(repl), 'files changed,', len(extra), 'added')
print('places', stats, '| objects added', len(placed), '| build plots emptied', len(plots), '| buildings locked', len(locked))
for title, (x, y, kind), *_ in SITES:
    print('  %-10s at %4d, %4d (%s)' % (title, x, y, kind))
print('check', big.check(DST, 3767 + len(extra)))
