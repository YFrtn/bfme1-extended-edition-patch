"""Version 33, applied on top of ExtendedEdition_v32.big.

  The level 10 blows no longer throw heroes: HeroResist of their shock wave goes from 0.75 to 1.0.
  Ordinary troops are thrown as before; the damage to heroes is unchanged.

Usage: python3 -I stage33.py <v32.big> <v33.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
KEY = 'data\\ini\\weapon.ini'
t = big.read_file(SRC, KEY).decode('latin-1')
WEAPONS = ['RohanGimliAxeLevel10', 'LegolasBowWarheadLevel10', 'GondorAragornSwordLevel10', 'BoromirSwordLevel10', 'EomerSwordLevel10',
           'GandalfSwordLevel10', 'TheodenSwordLevel10', 'EowynSwordLevel10']
for name in WEAPONS:
    m = re.search(r'(?m)^Weapon ' + name + r'[ \t]*\r?$', t)
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
    blk, k = re.subn(r'(?m)^(\s*HeroResist\s*=\s*)[\d.]+', r'\g<1>1.0', t[m.start():end])
    assert k == 1, name
    t = t[:m.start()] + blk + t[end:]
    print(name, 'HeroResist = 1.0')
n = big.rebuild(SRC, DST, {KEY: t.encode('latin-1')})
print('written', DST, n, 'entries; check', big.check(DST))
