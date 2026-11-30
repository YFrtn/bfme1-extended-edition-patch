"""Version 25, applied on top of ExtendedEdition_v24.big.

  Legolas at level 10: his arrows throw back the enemy they hit and those standing right next to it.
  Same wiring as Gimli in version 24: level 10 grants an object upgrade, the upgrade switches the weapon set.

Usage: python3 -I stage25.py <v24.big> <v25.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
UPG = 'Upgrade_LegolasLevel10Knock'
repl = {}


def rd(name):
    return big.read_file(SRC, name).decode('latin-1')


def nl(t):
    return '\r\n' if '\r\n' in t else '\n'


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


def weapon(t, name):
    a = t.index('Weapon ' + name)
    assert re.match(r'Weapon ' + name + r'[ \t]*\r?\n', t[a:]), name
    return t[a:re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a]


# --- upgrade
name = 'data\\ini\\upgrade.ini'
t = rd(name)
e = nl(t)
assert UPG not in t
repl[name] = (t.rstrip() + e + e + e.join(['Upgrade ' + UPG, '  Type = OBJECT', 'End', ''])).encode('latin-1')

# --- level 10 grants it, next to the upgrade it already grants
name = 'data\\ini\\experiencelevels.ini'
t = rd(name)
a = t.index('LegolasLevel10')
b = re.search(r'(?mi)^End[ \t]*\r?$', t[a:]).start() + a
blk = sub(r'(?m)^(\s*Upgrades\s*=\s*Upgrade_LegolasMonsterSlayer)[ \t]*(\r?)$', r'\1 ' + UPG + r'\2', t[a:b])
repl[name] = (t[:a] + blk + t[b:]).encode('latin-1')

# --- weapons: the same bow, whose arrow also pushes
name = 'data\\ini\\weapon.ini'
t = rd(name)
e = nl(t)
bow = weapon(t, 'LegolasBow').replace('Weapon LegolasBow', 'Weapon LegolasBowLevel10', 1)
bow = sub(r'(WarheadTemplateName\s*=\s*)LegolasBowWarhead\b', r'\1LegolasBowWarheadLevel10', bow)
head = weapon(t, 'LegolasBowWarhead').replace('Weapon LegolasBowWarhead', 'Weapon LegolasBowWarheadLevel10', 1)
head = sub(r'(?m)^(\s*Radius\s*=\s*)0\.0', r'\g<1>20.0', head)
head = re.sub(r'End[ \t]*\r?$', '', head).rstrip(' \t') + e.join([
    '  MetaImpactNugget', '    HeroResist = .75', '    ShockWaveAmount = 35', '    ShockWaveRadius = 20', '    ShockWaveArc = 360',
    '    ShockWaveTaperOff = 1.0', '    ShockWaveSpeed = 0.0', '    ShockWaveZMult = 1.2', '  End', 'End'])
repl[name] = (t.rstrip() + e + e + '; --- added: Legolas at level 10 ---' + e + bow + e + e + head + e).encode('latin-1')

# --- Legolas: upgraded weapon set and the module that switches to it
name = 'data\\ini\\object\\goodfaction\\units\\rohan\\legolas.ini'
t = rd(name)
e = nl(t)
m = re.search(r'(?m)^Object RohanLegolas[ \t]*\r?$', t)
end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
o = t[m.start():end]
sets = list(re.finditer(r'(?ms)^[ \t]*WeaponSet[ \t]*\r?\n.*?^[ \t]*End[ \t]*\r?\n', o))
assert len(sets) == 1 and 'PLAYER_UPGRADE' not in o
up = sub(r'(Conditions\s*=\s*)None', r'\1PLAYER_UPGRADE', sets[0].group(0))
up = sub(r'(Weapon\s*=\s*PRIMARY\s+)LegolasBow\b', r'\1LegolasBowLevel10', up)
module = e.join(['  Behavior = WeaponSetUpgrade ModuleTag_LegolasLevel10Knock', '    TriggeredBy = ' + UPG, '  End', ''])
o = o[:sets[0].end()] + up + module + o[sets[0].end():]
repl[name] = (t[:m.start()] + o + t[end:]).encode('latin-1')

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
print(up.replace('\r', ''), module.replace('\r', ''))
print(re.search(r'Upgrades[^\r\n]*', blk).group(0))
print(head.replace('\r', ''))
print('check', big.check(DST))
