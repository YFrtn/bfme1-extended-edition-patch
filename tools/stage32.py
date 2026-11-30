"""Version 32, applied on top of ExtendedEdition_v31.big. Hero maps, round three.

  13. Two more hero maps: Hero Quest Eight (Enedwaith, 8 players), Hero Quest Winter (Arnor, 6 players).
  14. Two difficulty copies of Hero Quest: Easy (no promoted guards, lords half-trained, more start gold)
      and Nightmare (every guard doubled and at top rank, the great lords with twice the health).
  15. A free guardian, a mountain troll, beside the road out of every camp on every hero map.

The map machinery (class Work) is taken from stage29.py as it is.
Usage: python3 -I stage32.py <v31.big> <v32.big>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src29 = open(os.path.join(HERE, 'stage29.py')).read()
exec(compile(src29[:src29.index("mc = big.read_file(SRC, 'Maps")], 'stage29-head', 'exec'))     # imports, helpers, class Work

mc = big.read_file(SRC, 'Maps\\mapcache.ini').decode('latin-1').replace('\r\r\n', '\r\n')
strings = big.read_file(SRC, 'data\\lotr.str').decode('latin-1')
e, se = '\r\n', ('\r\n' if '\r\n' in strings else '\n')
HQ_INI = big.read_file(SRC, 'Maps\\map mp hero quest\\map.ini').decode('latin-1').rstrip()      # build ban + hero prices
assert 'Hero prices' in HQ_INI and 'EmptyCommandSet' in HQ_INI
report = []


def add_key(w, key):
    m = w.m
    if key not in m.ids:
        nid = max(m.names) + 1
        m.names[nid], m.ids[key] = key, nid
        m.head = b'CkMp' + struct.pack('<I', len(m.names)) + b''.join(
            bytes([len(s)]) + s.encode('latin-1') + struct.pack('<I', i) for i, s in m.names.items())


def guardians(w):
    n = 0
    for num, (sx, sy) in sorted(w.starts.items()):
        team = f'PlyrCivilian/Player_{num}_Inherit'
        road = [o for o in w.m.objects if o['name'] == 'Center1' and w.owner(o) == team] or \
               [o for o in w.m.objects if re.fullmatch(r'(Center|Flank)\d', o['name']) and w.owner(o) == team]
        if road:
            c = min(road, key=lambda o: math.hypot(o['x'] - sx, o['y'] - sy))
            w.place('MordorMountainTroll', c['x'], c['y'], owner=team, level=3)
            n += 1
    return n


def register(src_map, new_name, label, title, desc, new_map, ini):
    global mc, strings
    extra[f'Maps\\{new_name}\\{new_name}.map'] = new_map
    extra[f'Maps\\{new_name}\\map.ini'] = ini.encode('latin-1')
    for suffix in ('.wak', '_art.tga', '_pic.tga'):
        hit = [n for n, o, s in ents if n.lower() == f'maps\\{src_map}\\{src_map}{suffix}']
        if hit:
            extra[f'Maps\\{new_name}\\{new_name}{suffix}'] = big.read_file(SRC, hit[0])
    a = mc.index('MapCache ' + esc(f'maps\\{src_map}\\{src_map}.map'))
    b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
    entry = mc[a:b].replace(esc(f'maps\\{src_map}\\{src_map}.map'), esc(f'maps\\{new_name}\\{new_name}.map'), 1)
    entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), entry)
    entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
    entry = sub(r'(displayName\s*=\s*)\S+', lambda q: q.group(1) + esc('$Map:' + label, wide=True), entry)
    entry = sub(r'(description\s*=\s*)\S+', lambda q: q.group(1) + esc('Map:' + label + '/Desc', wide=True), entry)
    mc = mc.rstrip() + e + e + entry.rstrip() + e
    assert 'Map:' + label not in strings
    strings = strings.rstrip() + se + se + se.join(['Map:' + label, '"' + title + '"', 'END', '', 'Map:' + label + '/Desc', '"' + desc + '"', 'END', '']) + se


def recache(folder, new_map):
    global mc
    a = mc.index('MapCache ' + esc(f'maps\\{folder}\\{folder}.map'))
    b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
    entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), mc[a:b])
    entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
    mc = mc[:a] + entry + mc[b:]


# ---------------------------------------------------------------- 14. difficulty copies, made before the guardians are added
HQ = 'map mp hero quest'
base_raw = refpack.decompress(big.read_file(SRC, f'Maps\\{HQ}\\{HQ}.map'))

w = Work(base_raw, 'E')
half = 0
for o in w.m.objects:
    if w.mine(o) and w.owner(o) == CREEPS:
        for q in o['props']:
            if q[0] == 'objectVeterancy':
                q[2] = max(1, q[2] // 2) if o['name'] in LORDS else 1
                half += 1
for sx, sy in w.starts.values():
    w.place(BIG, sx, sy + 110, owner=NEUTRAL)
g = guardians(w)
register('map mp lebennin', 'map mp hero quest easy', 'MAPMPHeroQuestEasy', 'Hero Quest Easy',
         'Hero Quest for a calm game. Guards are untrained, the lords are at half their level, and a chest with 5000 lies beside every camp. '
         '\\n Nothing can be built. \\n Number of Players: 6', w.pack(), HQ_INI)
report.append(('hero quest easy', {'ranks lowered': half, 'guardians': g}))

w = Work(base_raw, 'N')
add_key(w, 'objectMaxHPs')
GREAT = {'MordorSauronNew': 10000, 'ElvenGaladrielHero': 10000, 'MordorBalrogHero': 10000, 'GondorIsildur': 10000, 'ElvenGilGalad': 10000, 'WyrmHero': 10000}
twins, tough, top = [], 0, 0
for o in list(w.m.objects):
    if not (w.mine(o) and w.owner(o) == CREEPS):
        continue
    if o['name'] in GREAT:
        o['props'] = [q for q in o['props'] if q[0] != 'objectMaxHPs'] + [['objectMaxHPs', 1, GREAT[o['name']]]]
        tough += 1
    elif o['name'] not in LORDS:
        cap = CAP.get(o['name'], 1)
        o['props'] = [q for q in o['props'] if q[0] != 'objectVeterancy'] + ([['objectVeterancy', 1, cap]] if cap > 1 else [])
        top += 1
        twins.append(o)
for o in twins:
    w.place(o['name'], o['x'] + 35, o['y'] + 35, angle=o['angle'], level=CAP.get(o['name'], 1))
g = guardians(w)
register('map mp lebennin', 'map mp hero quest nightmare', 'MAPMPHeroQuestNightmare', 'Hero Quest Nightmare',
         'Hero Quest for the brave. Every guard post is doubled and at its top rank. Sauron, the Balrog, Galadriel, Isildur, Gil-galad and the Wyrm have twice their health. '
         '\\n Nothing can be built. \\n Number of Players: 6', w.pack(), HQ_INI)
report.append(('hero quest nightmare', {'guards doubled': len(twins), 'great lords toughened': tough, 'guardians': g}))

# ---------------------------------------------------------------- 15. guardians on the hero maps that already exist
for folder, tag in (('map mp hero quest', 'G'), ('map mp hero quest forlindon', 'H'), ('map mp hero quest duel', 'I'), ('map mp hero quest teams', 'J')):
    key = f'Maps\\{folder}\\{folder}.map'
    w = Work(refpack.decompress(big.read_file(SRC, key)), tag)
    g = guardians(w)
    new_map = w.pack()
    repl[key.lower()] = new_map
    recache(folder, new_map)
    report.append((folder, {'guardians': '%d of %d' % (g, len(w.starts))}))

# ---------------------------------------------------------------- 13. new maps
for src_map, new_name, label, title, tag, players, lead in (
        ('map mp enedwaith', 'map mp hero quest eight', 'MAPMPHeroQuestEight', 'Hero Quest Eight', 'K', 8, 'Heroes only, for eight players.'),
        ('map mp arnor', 'map mp hero quest winter', 'MAPMPHeroQuestWinter', 'Hero Quest Winter', 'L', 6, 'Heroes only, in the snows of Arnor.')):
    w = Work(refpack.decompress(big.read_file(SRC, f'Maps\\{src_map}\\{src_map}.map')), tag)
    assert len(w.starts) == players, len(w.starts)
    where, stats = w.populate()
    where2, stats2 = w.enhance(5)
    where.update(where2)
    stats.update(stats2)
    stats['guardians'] = guardians(w)
    own = [n for n, o, s in ents if n.lower() == f'maps\\{src_map}\\map.ini']
    own_ini = (big.read_file(SRC, own[0]).decode('latin-1').rstrip() + '\r\n\r\n') if own else ''
    sides = {k: side(w, *v) for k, v in where.items()}
    desc = lead + ' Nothing can be built. \\n ' + ' \\n '.join('%s: %s' % kv for kv in sides.items()) + ' \\n Number of Players: %d' % players
    register(src_map, new_name, label, title, desc, w.pack(), own_ini + HQ_INI)
    stats['objects'] = w.count
    report.append((new_name, sides))
    report.append((new_name, stats))

repl['maps\\mapcache.ini'] = mc.encode('latin-1')
repl['data\\lotr.str'] = strings.encode('latin-1')
names = {n.lower() for n, o, s in ents}
assert all(k in names for k in repl), [k for k in repl if k not in names]
n = big.rebuild(SRC, DST, repl, extra)
print('written', DST, n, 'entries;', len(repl), 'files changed,', len(extra), 'added')
for name, info in report:
    print('==', name, info)
print('check', big.check(DST, len(ents) + len(extra)))
