"""Version 27, applied on top of ExtendedEdition_v26.big.

  Legolas: bow damage 60 -> 80 (plain and level-10 warheads), knives 40 -> 60.

Usage: python3 -I stage27.py <v26.big> <v27.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
KEY = 'data\\ini\\weapon.ini'
t = big.read_file(SRC, KEY).decode('latin-1')
for name, old, new in (('LegolasBowWarhead', 60, 80), ('LegolasBowWarheadLevel10', 60, 80), ('LegolasSword', 40, 60)):
    m = re.search(r'(?m)^Weapon ' + name + r'[ \t]*\r?$', t)
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
    blk, k = re.subn(r'(?m)^(\s*Damage\s*=\s*)%d\b' % old, r'\g<1>%d' % new, t[m.start():end])
    assert k == 1, name
    t = t[:m.start()] + blk + t[end:]
    print(name, old, '->', new)
n = big.rebuild(SRC, DST, {KEY: t.encode('latin-1')})
print('written', DST, n, 'entries; check', big.check(DST))
