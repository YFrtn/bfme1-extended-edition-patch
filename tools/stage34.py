"""Version 34, applied on top of ExtendedEdition_v33.big.

  On the hero maps the computer players had 5000 at the start and no income (they do not pick up chests),
  so they bought one cheap hero and stopped. Every camp now gets four farms beside its road, owned by
  whoever starts there: a steady income for the computer players (and for the human).

Usage: python3 -I stage34.py <v33.big> <v34.big>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src29 = open(os.path.join(HERE, 'stage29.py')).read()
exec(compile(src29[:src29.index("mc = big.read_file(SRC, 'Maps")], 'stage29-head', 'exec'))     # imports, helpers, class Work

FARM, COUNT = 'RohanFarm', 4
assert FARM in objects
mc = big.read_file(SRC, 'Maps\\mapcache.ini').decode('latin-1').replace('\r\r\n', '\r\n')
folders = sorted({n.split('\\')[1] for n, o, s in ents if n.lower().startswith('maps\\map mp hero quest') and n.lower().endswith('.map')})
assert len(folders) == 8, folders
for i, folder in enumerate(folders):
    key = f'Maps\\{folder}\\{folder}.map'
    w = Work(refpack.decompress(big.read_file(SRC, key)), 'R%d' % i)
    done = []
    for num, (sx, sy) in sorted(w.starts.items()):
        team = f'PlyrCivilian/Player_{num}_Inherit'
        road = [o for o in w.m.objects if o['name'] == 'Center1' and w.owner(o) == team] or \
               [o for o in w.m.objects if re.fullmatch(r'(Center|Flank)\d', o['name']) and w.owner(o) == team]
        if not road:
            done.append(0)
            continue
        c = min(road, key=lambda o: math.hypot(o['x'] - sx, o['y'] - sy))
        picked = []
        for radius in (340, 260, 430, 520, 200):          # widen or tighten the circle until the camp has its farms
            ring = [(c['x'] + radius * math.cos(a), c['y'] + radius * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))]
            ring = [p for p in ring if w.inside(*p, 100) and all(math.hypot(p[0] - ux, p[1] - uy) > 165 for ux, uy in w.used)
                    and math.hypot(p[0] - sx, p[1] - sy) > 260]
            ring.sort(key=lambda p: w.rough(*p, 9))
            for p in ring:
                if len(picked) < COUNT and all(math.hypot(p[0] - q[0], p[1] - q[1]) > 165 for q in picked):
                    picked.append(p)
        for p in picked:
            w.place(FARM, p[0], p[1], owner=team)
            w.used.append(p)
        done.append(len(picked))
    new_map = w.pack()
    repl[key.lower()] = new_map
    a = mc.index('MapCache ' + esc(f'maps\\{folder}\\{folder}.map'))
    b = re.search(r'(?m)^END[ \t]*\r?$', mc[a:]).end() + a
    entry = sub(r'(fileSize\s*=\s*)\d+', lambda q: q.group(1) + str(len(new_map)), mc[a:b])
    entry = sub(r'(fileCRC\s*=\s*)\d+', lambda q: q.group(1) + str(crc(new_map)), entry)
    mc = mc[:a] + entry + mc[b:]
    print('%-30s farms per camp %s' % (folder, done))
repl['maps\\mapcache.ini'] = mc.encode('latin-1')
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed; check', big.check(DST, len(ents)))
