"""Version 36, applied on top of ExtendedEdition_v35.big.

  Fix for the crash when a hero map loads: "An upgrade module references Upgrade_IsildurSonicBlade,
  which is not an Upgrade". Isildur's object in the original mod names an upgrade that upgrade.ini never
  defines; the game stops as soon as an Isildur is created (he stands on the hero maps since version 29,
  and buying him in Gondor's keep would have crashed the same way). The upgrade is now defined.
  Same kind of gap closed for Shagrat (a leadership bonus list that does not exist) and the Galadhrim guard.

Usage: python3 -I stage36.py <v35.big> <v36.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
repl = {}
E = '\r\n'

KEY = 'data\\ini\\upgrade.ini'
t = big.read_file(SRC, KEY).decode('latin-1')
for upg in ('Upgrade_IsildurSonicBlade', 'Upgrade_GaladhrimGuard'):
    assert not re.search(r'(?m)^Upgrade[ \t]+' + upg + r'\b', t)
    t = t.rstrip() + E + E + E.join(['Upgrade ' + upg, '  Type = OBJECT', 'End', ''])
repl[KEY] = t.encode('latin-1')

KEY = 'data\\ini\\attributemodifier.ini'
t = big.read_file(SRC, KEY).decode('latin-1')
assert not re.search(r'(?m)^ModifierList[ \t]+ShagratPassiveLeadership\b', t)
m = re.search(r'(?m)^ModifierList[ \t]+AragornPassiveLeadership[ \t]*\r?$', t)
end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
blk = t[m.start():end].rstrip('\r').replace('AragornPassiveLeadership', 'ShagratPassiveLeadership', 1)
repl[KEY] = (t.rstrip() + E + E + '; --- added: named by Shagrat, missing in the original mod' + E + blk + E).encode('latin-1')
print(blk.replace('\r', ''))

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries; check', big.check(DST))
