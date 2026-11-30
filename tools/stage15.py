"""Version 15, applied on top of ExtendedEdition_v14.big.

  Gondor: Isildur replaces Galadriel in the keep. Isildur becomes a top-tier hero like Sauron and Galadriel:
  15000 to buy, 5000 health, and his sword sweeps the area in front of him and throws enemies back.

Usage: python3 -I stage15.py <dir with text files extracted from v14> <v14.big> <v15.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

BASE, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
repl = {}


def rd(p):
    return open(os.path.join(BASE, p), 'rb').read().decode('latin-1')


def put(p, t):
    repl[p.replace('/', '\\').lower()] = t.encode('latin-1')


def nl(t):
    return '\r\n' if '\r\n' in t else '\n'


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


# --- 1. Isildur: price, health, revive price
p = 'data/ini/object/goodfaction/units/elven/isildur.ini'
t = rd(p)
t = sub(r'(?m)^(#define ISILDURV_BUILDCOST\s+)3000', r'\g<1>15000', t)
t = sub(r'(?m)^(#define ISILDURV_BUILDTIME\s+)30', r'\g<1>60', t)
t = sub(r'(?m)^(#define ISILDURV_HEALTH\s+)1500', r'\g<1>5000', t)
a = t.index('Behavior = RespawnUpdate ModuleTag_RespawnUpdate', t.index('Object GondorIsildur'))
b = re.search(r'(?m)^[ \t]*End[ \t]*\r?$', t[a:]).start() + a
blk, k = re.subn(r'(Respawn(?:Rules|Entry)\s*=[^\r\n]*?Cost:)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 6700), t[a:b])
assert k == 10, k
put(p, t[:a] + blk + t[b:])

# --- 2. Isildur's sword: heavy sweeping blow with knockback, modelled on Sauron's mace
p = 'data/ini/weapon.ini'
t = rd(p)
e = nl(t)
a = t.index('Weapon GondorIsildurSwordNew')
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
w = t[a:b]
w = sub(r'(?m)^(\s*MeleeWeapon\s*=\s*Yes)[ \t]*(\r?)$', lambda q: q.group(1) + q.group(2) + '\n  DamageDealtAtSelfPosition = Yes' + q.group(2), w)
w = sub(r'(?m)^(\s*Damage\s*=\s*)ISILDURV_DAMAGE2', r'\g<1>300', w)
w = sub(r'(?m)^(\s*Radius\s*=\s*)0\.0', lambda q: q.group(1) + '45.0' + e + '    DamageArc     = 100', w)
knock = ['  MetaImpactNugget', '    HeroResist = .75', '    ShockWaveAmount = 55', '    ShockWaveRadius = 45', '    ShockWaveArc = 110',
         '    ShockWaveTaperOff = 1.0', '    ShockWaveSpeed = 0.0', '    ShockWaveZMult = 1.4', '  End', 'End']
w = re.sub(r'End[ \t]*\r?$', '', w).rstrip(' \t') + e.join(knock)
put(p, t[:a] + w + t[b:])

# --- 3. Gondor: Isildur instead of Galadriel
p = 'data/ini/playertemplate.ini'
t = rd(p)
a = t.index('PlayerTemplate FactionGondor')
b = t.index('\nEnd', a)
blk = t[a:b]
assert blk.count('ElvenGaladrielHero') == 1 and 'GondorIsildur' not in blk
put(p, t[:a] + blk.replace('ElvenGaladrielHero', 'GondorIsildur') + t[b:])

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed:', ', '.join(sorted(repl)))
print('check', big.check(DST, 3767))
