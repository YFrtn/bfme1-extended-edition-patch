"""Version 23, applied on top of ExtendedEdition_v22.big.

  The Dwarves faction leaves the faction list and Dain leaves Rohan's keep; Eowyn returns in his place.
  The faction is switched off with PlayableSide = No rather than deleted, so every place that names the
  side (base flags, announcer, control bar) still refers to something that exists.

Usage: python3 -I stage23.py <v22.big> <v23.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
KEY = 'data\\ini\\playertemplate.ini'
t = big.read_file(SRC, KEY).decode('latin-1')


def block(name):
    a = t.index('PlayerTemplate ' + name)
    return a, t.index('\nEnd', a)


a, b = block('FactionDwarves')
blk, k = re.subn(r'(?m)^(\s*PlayableSide\s*=\s*)Yes', r'\1No', t[a:b])
assert k == 1
t = t[:a] + blk + t[b:]

a, b = block('FactionRohan')
blk = t[a:b]
assert len(re.findall(r'\bDwarvenDainHero\b', blk)) == 1 and 'RohanEowyn' not in blk
t = t[:a] + re.sub(r'\bDwarvenDainHero\b', 'RohanEowyn', blk) + t[b:]

n = big.rebuild(SRC, DST, {KEY: t.encode('latin-1')})
print('written', DST, n, 'entries')
for m in re.finditer(r'(?m)^PlayerTemplate (\S+)|^\s*PlayableSide\s*=\s*(\S+)|^\s*BuildableHeroesMP\s*=\s*([^\r\n]*)', t):
    if m.group(1):
        cur = m.group(1)
    elif m.group(2):
        play = m.group(2)
    elif cur in ('FactionRohan', 'FactionDwarves'):
        print('  ', cur, 'playable', play, '|', m.group(3))
print('check', big.check(DST))
