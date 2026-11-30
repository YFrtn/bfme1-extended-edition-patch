"""Version 24, applied on top of ExtendedEdition_v23.big.

  Gimli at level 10: his ordinary axe blow hits everything around him and throws enemies back.
  Level 10 grants an object upgrade; the upgrade switches Gimli to a weapon set with the new axe.

Usage: python3 -I stage24.py <v23.big> <v24.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
UPG = 'Upgrade_GimliLevel10Knock'
repl = {}


def rd(name):
    return big.read_file(SRC, name).decode('latin-1')


def nl(t):
    return '\r\n' if '\r\n' in t else '\n'


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


# --- upgrade
name = 'data\\ini\\upgrade.ini'
t = rd(name)
e = nl(t)
assert UPG not in t
repl[name] = (t.rstrip() + e + e + e.join(['Upgrade ' + UPG, '  Type = OBJECT', 'End', ''])).encode('latin-1')

# --- level 10 grants it
name = 'data\\ini\\experiencelevels.ini'
t = rd(name)
a = t.index('GimliLevel10')
b = re.search(r'(?mi)^End[ \t]*\r?$', t[a:]).start() + a
blk = t[a:b]
assert 'Upgrades' not in blk and 'RohanGimli' in blk
blk = sub(r'(?m)^(\s*)(Rank\s*=\s*10[ \t]*)(\r?)$', lambda q: q.group(1) + q.group(2) + q.group(3) + '\n' + q.group(1) + 'Upgrades = ' + UPG + q.group(3), blk)
repl[name] = (t[:a] + blk + t[b:]).encode('latin-1')

# --- weapon: the plain axe, but all around and with knockback
name = 'data\\ini\\weapon.ini'
t = rd(name)
e = nl(t)
a = t.index('Weapon RohanGimliAxe')
assert re.match(r'Weapon RohanGimliAxe[ \t]*\r?\n', t[a:])
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
w = t[a:b].replace('Weapon RohanGimliAxe', 'Weapon RohanGimliAxeLevel10', 1)
w = sub(r'(?m)^(\s*MeleeWeapon\s*=\s*Yes)[ \t]*(\r?)$', lambda q: q.group(1) + q.group(2) + '\n  DamageDealtAtSelfPosition = Yes' + q.group(2), w)
w = sub(r'(?m)^(\s*Radius\s*=\s*)0\.0', r'\g<1>40.0', w)
w = re.sub(r'End[ \t]*\r?$', '', w).rstrip(' \t') + e.join([
    '  MetaImpactNugget', '    HeroResist = .75', '    ShockWaveAmount = 45', '    ShockWaveRadius = 40', '    ShockWaveArc = 360',
    '    ShockWaveTaperOff = 1.0', '    ShockWaveSpeed = 0.0', '    ShockWaveZMult = 1.3', '  End', 'End'])
repl[name] = (t.rstrip() + e + e + '; --- added: Gimli at level 10 ---' + e + w + e).encode('latin-1')

# --- Gimli: weapon sets for the upgraded state, and the module that switches to them
name = 'data\\ini\\object\\goodfaction\\units\\rohan\\gimli.ini'
t = rd(name)
e = nl(t)
m = re.search(r'(?m)^Object RohanGimli[ \t]*\r?$', t)
end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
o = t[m.start():end]
sets = list(re.finditer(r'(?ms)^[ \t]*WeaponSet[ \t]*\r?\n.*?^[ \t]*End[ \t]*\r?\n', o))
assert len(sets) == 2 and 'WEAPONSET_TOGGLE_1' in sets[1].group(0)
plain = sub(r'(Conditions\s*=\s*)None', r'\1PLAYER_UPGRADE', sets[0].group(0))
plain = sub(r'(Weapon\s*=\s*PRIMARY\s+)RohanGimliAxe\b', r'\1RohanGimliAxeLevel10', plain)
toggled = sub(r'(Conditions\s*=\s*)WEAPONSET_TOGGLE_1', r'\1WEAPONSET_TOGGLE_1 PLAYER_UPGRADE', sets[1].group(0))
module = e.join(['  Behavior = WeaponSetUpgrade ModuleTag_GimliLevel10Knock', '    TriggeredBy = ' + UPG, '  End', ''])
o = o[:sets[1].end()] + plain + toggled + module + o[sets[1].end():]
repl[name] = (t[:m.start()] + o + t[end:]).encode('latin-1')

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
print(plain.replace('\r', ''), toggled.replace('\r', ''), module.replace('\r', ''))
print(blk.replace('\r', '')[-160:])
print('check', big.check(DST))
