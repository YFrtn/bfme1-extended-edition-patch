"""Version 29, applied on top of ExtendedEdition_v28.big.

  Hero maps, round two.
  Both existing maps (Hero Quest, Hero Quest Forlindon) and two new ones
  (Hero Quest Duel from Fords of Isen, 2 players; Hero Quest Teams from Mouths of Entwash, 2 against 2) get:
    - lords at their top level, guards promoted;
    - more lords: the Wyrm, the King of the Dead, Gil-galad, Isildur, an eagle eyrie;
    - a healing well, a hero statue and a creature lair (mercenaries) for every camp;
    - unguarded chests off the roads and one ambush with a big chest;
    - cheaper top heroes on these maps only (map.ini).

Usage: python3 -I stage29.py <v28.big> <v29.big>
"""
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bfmemap
import big
import refpack

SRC, DST = sys.argv[1], sys.argv[2]
CREEPS, NEUTRAL = 'PlyrCreeps/teamPlyrCreeps', '/team'
BIG, LEVEL = 'TreasureChest5000', 'TreasureChestLevelUpMedium'
BASE_KEYS = ('objectInitialHealth', 'objectEnabled', 'objectIndestructible', 'objectUnsellable', 'objectPowered',
             'objectRecruitableAI', 'objectTargetable', 'originalOwner', 'uniqueID', 'objectLayer')
repl, extra = {}, {}


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


_, ents = big.read_index(SRC)
objects = {}
for n, off, size in ents:
    if n.lower().startswith('data\\ini\\') and n.lower().endswith('.ini'):
        objects.update(dict.fromkeys(re.findall(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)', big.read_file(SRC, n).decode('latin-1'))))
ex = big.read_file(SRC, 'data\\ini\\experiencelevels.ini').decode('latin-1').replace('\r', '')
CAP = {}
for mm in re.finditer(r'(?m)^ExperienceLevel[ \t]+\S+\n(.*?)^End', ex, re.S):
    r, t = re.search(r'Rank\s*=\s*(\d+)', mm.group(1)), re.search(r'TargetNames\s*=\s*([^\n;]*)', mm.group(1))
    if r and t:
        for nm in t.group(1).split():
            CAP[nm] = max(CAP.get(nm, 1), int(r.group(1)))

LORDS = {'MordorSauronNew', 'MordorBalrogHero', 'ElvenGaladrielHero', 'MordorShelob', 'MordorDrummerTroll', 'MordorWitchKingNew',
         'MordorNazgulOnFoot2', 'MordorNazgulOnFoot3', 'WyrmHero', 'DeadKingHero', 'ElvenGilGalad', 'GondorIsildur', 'GondorGwaihirHero1',
         'GondorGwaihirHero2'}
WEAK = {'GoblinFighterHorde', 'MordorGoblinArcherHorde'}       # the first enemies stay as they are


def rank(name):
    if name in LORDS:
        return CAP.get(name, 1)
    return 1 if name in WEAK else min(CAP.get(name, 1), 3)


class Work:
    def __init__(self, raw, tag):
        self.m = m = bfmemap.Map(raw)
        self.tag, self.count = tag, 0
        head = b'CkMp' + struct.pack('<I', len(m.names)) + b''.join(
            bytes([len(s)]) + s.encode('latin-1') + struct.pack('<I', i) for i, s in m.names.items())
        assert head == m.head
        for key in ('objectVeterancy',):
            if key not in m.ids:
                nid = max(m.names) + 1
                m.names[nid], m.ids[key] = key, nid
        m.head = b'CkMp' + struct.pack('<I', len(m.names)) + b''.join(
            bytes([len(s)]) + s.encode('latin-1') + struct.pack('<I', i) for i, s in m.names.items())
        hd = m.chunk('HeightMapData')[2]
        self.w, self.h, self.border, nb = struct.unpack_from('<4I', hd, 0)
        p = 16 + 8 * nb
        size = struct.unpack_from('<I', hd, p)[0]
        assert size == self.w * self.h and len(hd) == p + 4 + 2 * size
        self.heights = struct.unpack_from('<%dH' % size, hd, p + 4)
        self.size = ((self.w - 2 * self.border) * 10.0, (self.h - 2 * self.border) * 10.0)
        self.starts = {}
        for o in m.objects:
            for k, _, v in o['props']:
                if k == 'waypointName' and re.fullmatch(r'Player_\d_Start', str(v)):
                    self.starts[int(v[7])] = (o['x'], o['y'])
        src = next(o for o in m.objects if set(BASE_KEYS) <= {q[0] for q in o['props']} and 'Waypoint' not in o['name'])
        self.tmpl = {'ver': src['ver'], 'props': [q for q in src['props'] if q[0] in BASE_KEYS]}
        self.used = [(o['x'], o['y']) for o in m.objects if self.mine(o)]

    def mine(self, o):
        return any(k == 'uniqueID' and ' HQ' in str(v) for k, _, v in o['props'])

    def owner(self, o):
        return next(v for k, _, v in o['props'] if k == 'originalOwner')

    def dist(self, x, y):
        return min(math.hypot(x - sx, y - sy) for sx, sy in self.starts.values())

    def rough(self, x, y, r=6):
        cx, cy = int(x / 10) + self.border, int(y / 10) + self.border
        if not (r <= cx < self.w - r and r <= cy < self.h - r):
            return 1e9
        vals = [self.heights[j * self.w + i] for j in range(cy - r, cy + r + 1) for i in range(cx - r, cx + r + 1)]
        return max(vals) - min(vals)

    def inside(self, x, y, margin=120):
        return margin < x < self.size[0] - margin and margin < y < self.size[1] - margin

    def place(self, name, x, y, owner=CREEPS, angle=0.0, level=None):
        assert name in objects, 'unknown object ' + name
        self.count += 1
        props = [list(q) for q in self.tmpl['props']]
        for q in props:
            if q[0] == 'originalOwner':
                q[2] = owner
            elif q[0] == 'uniqueID':
                q[2] = f'{name} HQ{self.tag}{self.count}'
            elif q[0] == 'objectLayer':
                q[2] = 'Hero Quest'
            elif q[0] == 'objectInitialHealth':
                q[2] = 100
            elif q[0] in ('objectEnabled', 'objectPowered', 'objectRecruitableAI', 'objectTargetable'):
                q[2] = True
            elif q[0] in ('objectIndestructible', 'objectUnsellable'):
                q[2] = False
        if level is None and owner == CREEPS:
            level = rank(name)
        if level and level > 1:
            props.append(['objectVeterancy', 1, level])
        self.m.objects.append({'ver': self.tmpl['ver'], 'x': float(x), 'y': float(y), 'z': 0.0, 'angle': angle, 'flags': 0, 'name': name, 'props': props})

    def ring(self, x, y, names, radius, phase=0.0):
        for i, name in enumerate(names):
            ang = phase + 2 * math.pi * i / len(names)
            self.place(name, x + radius * math.cos(ang), y + radius * math.sin(ang), angle=ang)

    def loot(self, x, y, chests):
        for i, name in enumerate(chests):
            self.place(name, x + 30 * (i - (len(chests) - 1) / 2), y - 45, owner=NEUTRAL)

    def site(self, x, y, guards, radius, lord, chests):
        self.ring(x, y, guards, radius, phase=0.6)
        if lord:
            self.place(lord, x - 55, y + 55)
        self.loot(x, y, chests)
        self.used.append((x, y))

    def free(self, x, y, spacing, camp):
        return self.inside(x, y) and self.dist(x, y) >= camp and all(math.hypot(x - ux, y - uy) >= spacing for ux, uy in self.used)

    # places the map itself marks as ground: lairs, settlements, outposts (hard) and passes, animals, AI routes (soft)
    def hard(self):
        return [(o['x'], o['y']) for o in self.m.objects if not self.mine(o) and
                ('Lair' in o['name'] or 'PlotFlag' in o['name'] or o['name'] == 'ExpansionFlag')]

    def soft(self):
        return [(o['x'], o['y']) for o in self.m.objects if not self.mine(o) and
                (o['name'] in ('ChokePoint', 'Boar', 'Bear', 'ElkMale', 'ElkFemale') or re.fullmatch(r'(Flank|Backdoor|Center)[23]', o['name']))]

    # ---------------------------------------------------------------- a fresh map: the basic adventure
    def populate(self):
        stats = {'t1': 0, 't2': 0, 't3': 0}
        far = max(self.dist(x, y) for x, y in self.hard())
        named = [('Sauron', ['MordorWitchKingNew', 'MordorNazgulOnFoot2', 'MordorNazgulOnFoot3', 'MordorMountainTroll', 'MordorMountainTroll'], 170,
                  'MordorSauronNew', [BIG, BIG, BIG, LEVEL, LEVEL]),
                 ('Balrog', ['GoblinFighterHorde', 'GoblinFighterHorde', 'MordorCaveTroll'], 170, 'MordorBalrogHero', [BIG, BIG, LEVEL]),
                 ('Galadriel', ['RohanElvenWarriorHorde', 'RohanElvenWarriorHorde', 'RohanEntFir', 'RohanEntFir'], 170, 'ElvenGaladrielHero', [BIG, BIG, LEVEL]),
                 ('Shelob', ['GiantSpider', 'GiantSpider', 'GiantSpider', 'GiantSpider'], 140, 'MordorShelob', [BIG, LEVEL])]
        where = {}
        for x, y in sorted(self.hard(), key=lambda p: -self.dist(*p)):
            if named and self.free(x, y, 450, 700):
                title, guards, radius, lord, chests = named.pop(0)
                self.site(x, y, guards, radius, lord, chests)
                where[title] = (round(x), round(y))
        assert not named, [n[0] for n in named]
        for sx, sy in self.starts.values():
            self.place('TreasureChest1000', sx + 110, sy, owner=NEUTRAL)
            self.place('TreasureChest1000', sx - 110, sy, owner=NEUTRAL)
        tier2 = ['DolGuldurWargHorde', 'IsengardFighterHorde', 'MordorHaradrimHorde']
        i = 0
        for hardness, pts in ((1, self.hard()), (0, sorted(self.soft(), key=lambda p: -self.dist(*p)))):
            for x, y in pts:
                if not self.free(x, y, 300, 520):
                    continue
                i += 1
                d = self.dist(x, y) / far
                r = 130 if hardness else 85
                if d >= 0.8:
                    stats['t3'] += 1
                    self.site(x, y, ['MordorCaveTroll', 'MordorCaveTroll', 'MordorMountainTroll', 'GundabadFighterHorde'], r, None, [BIG])
                elif d >= 0.55:
                    stats['t2'] += 1
                    self.site(x, y, [tier2[i % 3], 'GiantSpider', 'GiantSpider'], r, None, ['TreasureChest1000'])
                else:
                    stats['t1'] += 1
                    self.site(x, y, ['GoblinFighterHorde'] + (['MordorGoblinArcherHorde'] if i % 2 else []), r, None, ['TreasureChest500'])
        return where, stats

    # ---------------------------------------------------------------- every hero map: the additions of version 29
    def enhance(self, lords):
        stats = {}
        # 1. levels for what already stands on the map
        n = 0
        for o in self.m.objects:
            if self.mine(o) and self.owner(o) == CREEPS and not any(q[0] == 'objectVeterancy' for q in o['props']):
                lv = rank(o['name'])
                if lv > 1:
                    o['props'].append(['objectVeterancy', 1, lv])
                    n += 1
        stats['promoted'] = n
        # 2. more lords, on the remotest free ground
        pool = [('Wyrm', ['GundabadFighterHorde', 'GundabadFighterHorde'], 150, 'WyrmHero', [BIG, LEVEL]),
                ('King of the Dead', ['MordorCaveTroll', 'MordorCaveTroll'], 150, 'DeadKingHero', [BIG, BIG, LEVEL]),
                ('Gil-galad', ['RohanElvenWarriorHorde', 'RohanElvenWarriorHorde', 'RohanElvenWarriorHorde'], 150, 'ElvenGilGalad', [BIG, BIG, LEVEL]),
                ('Isildur', ['GondorFighterHorde', 'GondorFighterHorde', 'GondorFighterHorde'], 150, 'GondorIsildur', [BIG, BIG, LEVEL]),
                ('Eagles', ['GondorGwaihirHero1', 'GondorGwaihirHero2'], 90, None, [BIG, LEVEL])][:lords]
        # They join the garrison of the remotest guard posts that have no lord yet (a post is found by its chest).
        where = {}
        mine = [o for o in self.m.objects if self.mine(o)]
        lordly = [(o['x'], o['y']) for o in mine if o['name'] in LORDS]
        posts = sorted({(o['x'], o['y'] + 45) for o in mine if o['name'].startswith('TreasureChest') and self.dist(o['x'], o['y']) > 700},
                       key=lambda q: -self.dist(*q))
        taken = []
        for x, y in posts:
            if not pool:
                break
            if any(math.hypot(x - lx, y - ly) < 420 for lx, ly in lordly + taken):
                continue
            title, guards, radius, lord, chests = pool.pop(0)
            self.ring(x, y, guards, 60 if lord else 40, phase=2.2)
            if lord:
                self.place(lord, x - 55, y + 55)
            for i, name in enumerate(chests):
                self.place(name, x + 30 * (i - (len(chests) - 1) / 2), y - 80, owner=NEUTRAL)
            taken.append((x, y))
            where[title] = (round(x), round(y))
        stats['lords missing'] = [p[0] for p in pool]
        # 3. an ambush, then chests nobody guards
        loose = 0
        ambush = None
        for x, y in sorted(self.soft(), key=lambda p: self.rough(*p)):
            if not self.free(x, y, 200, 450):
                continue
            if ambush is None and self.dist(x, y) > 700:
                ambush = (round(x), round(y))
                self.loot(x, y + 45, [BIG])
                self.ring(x, y, ['MordorMountainTroll', 'MordorMountainTroll', 'GundabadFighterHorde', 'GundabadFighterHorde'], 230, phase=0.3)
                self.used.append((x, y))
            elif loose < 6:
                loose += 1
                self.place('TreasureChest1000' if loose % 2 else 'TreasureChest500', x, y, owner=NEUTRAL)
                self.used.append((x, y))
        stats['ambush'], stats['loose chests'] = ambush, loose
        # 4. every camp: well, statue, creature lair, on the flattest ground beside the road out of the camp
        camps = 0
        for num, (sx, sy) in sorted(self.starts.items()):
            team = f'PlyrCivilian/Player_{num}_Inherit'
            road = [o for o in self.m.objects if o['name'] == 'Center1' and self.owner(o) == team] or \
                   [o for o in self.m.objects if re.fullmatch(r'(Center|Flank)\d', o['name']) and self.owner(o) == team]
            if not road:
                continue
            c = min(road, key=lambda o: math.hypot(o['x'] - sx, o['y'] - sy))
            ring = [(c['x'] + 190 * math.cos(a), c['y'] + 190 * math.sin(a)) for a in (2 * math.pi * k / 10 for k in range(10))]
            ring = [p for p in ring if self.inside(*p) and all(math.hypot(p[0] - ux, p[1] - uy) > 150 for ux, uy in self.used)]
            ring.sort(key=lambda p: self.rough(*p, 7))
            picked = []
            for p in ring:
                if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 110 for q in picked):
                    picked.append(p)
            for name, p in zip(('RohanWell', 'RohanHeroStatue', 'CreatureLairOutCamp'), picked):
                self.place(name, p[0], p[1], owner=team)
                self.used.append(p)
            camps += len(picked) >= 3
        stats['camps equipped'] = '%d of %d' % (camps, len(self.starts))
        return where, stats

    def pack(self):
        raw = self.m.to_bytes()
        again = bfmemap.Map(raw)
        assert len(again.objects) == len(self.m.objects) and again.to_bytes() == raw
        out = refpack.compress_stored(raw)
        assert refpack.decompress(out) == raw
        return out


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


def side(w, x, y):
    fx, fy = x / w.size[0], y / w.size[1]
    ns = 'north' if fy > 0.62 else 'south' if fy < 0.38 else ''
    ew = 'east' if fx > 0.62 else 'west' if fx < 0.38 else ''
    return (ns + '-' + ew).strip('-') or 'centre'


mc = big.read_file(SRC, 'Maps\\mapcache.ini').decode('latin-1')
mc = mc.replace('\r\r\n', '\r\n')      # earlier versions left a doubled carriage return after the last entry
strings = big.read_file(SRC, 'data\\lotr.str').decode('latin-1')
ban = big.read_file(SRC, 'Maps\\map mp hero quest\\map.ini').decode('latin-1').rstrip()
assert '999999' not in ban and 'Hero prices' not in ban
PRICES = {'MordorSauronNew': 9000, 'ElvenGaladrielHero': 9000, 'MordorBalrogHero': 9000, 'GondorIsildur': 9000, 'ElvenGilGalad': 9000, 'DeadKingHero': 12000}
price_ini = ['', '', '; --- Hero prices on the hero maps: gold comes from chests only, so the top heroes cost less', '']
for name, cost in PRICES.items():
    assert name in objects
    price_ini += ['Object ' + name, '  BuildCost = %d' % cost, 'End', '']
price_ini = '\r\n'.join(price_ini)

report = []
# ---- the two existing hero maps
for folder, tag in (('map mp hero quest', 'A'), ('map mp hero quest forlindon', 'F')):
    key = f'Maps\\{folder}\\{folder}.map'
    w = Work(refpack.decompress(big.read_file(SRC, key)), tag)
    where, stats = w.enhance(5)
    new_map = w.pack()
    repl[key.lower()] = new_map
    ini = big.read_file(SRC, f'Maps\\{folder}\\map.ini').decode('latin-1').rstrip()
    repl[f'maps\\{folder}\\map.ini'] = (ini + price_ini).encode('latin-1')
    a = mc.index('MapCache ' + esc(f'maps\\{folder}\\{folder}.map'))
    b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
    entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), mc[a:b])
    entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
    mc = mc[:a] + entry + mc[b:]
    report.append((folder, {k: side(w, *v) for k, v in where.items()}, stats, w.count))

# ---- two new maps
e = '\r\n' if '\r\n' in mc else '\n'
se = '\r\n' if '\r\n' in strings else '\n'
NEW = [('map mp fords of isen', 'map mp hero quest duel', 'MAPMPHeroQuestDuel', 'Hero Quest Duel', 'D', 2, 2,
        'Heroes only, one against one, a short game.'),
       ('map mp mouths of entwash', 'map mp hero quest teams', 'MAPMPHeroQuestTeams', 'Hero Quest Teams', 'T', 4, 5,
        'Heroes only, two against two: players 1 and 2 start side by side, players 3 and 4 side by side.')]
for src_map, new_name, label, title, tag, players, lords, lead in NEW:
    w = Work(refpack.decompress(big.read_file(SRC, f'Maps\\{src_map}\\{src_map}.map')), tag)
    assert len(w.starts) == players
    where, stats = w.populate()
    where2, stats2 = w.enhance(lords)
    where.update(where2)
    stats.update(stats2)
    new_map = w.pack()
    own = [n for n, o, s in ents if n.lower() == f'maps\\{src_map}\\map.ini']
    own_ini = (big.read_file(SRC, own[0]).decode('latin-1').rstrip() + '\r\n\r\n') if own else ''
    extra[f'Maps\\{new_name}\\{new_name}.map'] = new_map
    extra[f'Maps\\{new_name}\\map.ini'] = (own_ini + ban + price_ini).encode('latin-1')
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
    sides = {k: side(w, *v) for k, v in where.items()}
    desc = lead + ' Nothing can be built. \\n ' + ' \\n '.join('%s: %s' % kv for kv in sides.items()) + ' \\n Number of Players: %d' % players
    assert 'Map:' + label not in strings
    strings = strings.rstrip() + se + se + se.join(['Map:' + label, '"' + title + '"', 'END', '', 'Map:' + label + '/Desc', '"' + desc + '"', 'END', '']) + se
    report.append((new_name, sides, stats, w.count))

repl['maps\\mapcache.ini'] = mc.encode('latin-1')
repl['data\\lotr.str'] = strings.encode('latin-1')
names = {n.lower() for n, o, s in ents}
assert all(k in names for k in repl), [k for k in repl if k not in names]
n = big.rebuild(SRC, DST, repl, extra)
print('written', DST, n, 'entries;', len(repl), 'files changed,', len(extra), 'added')
for folder, sides, stats, count in report:
    print('==', folder, '| objects added', count)
    print('   ', sides)
    print('   ', stats)
print('check', big.check(DST, len(ents) + len(extra)))
