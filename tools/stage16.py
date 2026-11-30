"""Version 16, applied on top of ExtendedEdition_v15.big.

  Rohan:  Dain replaces Eowyn in the keep.
  Mordor: the Wyrm replaces the Mouth of Sauron in the keep.
  Both exist in the mod only as two-minute summons, so each gets a permanent hero copy.

Usage: python3 -I stage16.py <dir with text files extracted from v15> <v15.big> <v16.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

BASE, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
repl = {}
NOLIFE = r'(?ms)^[ \t]*Behavior\s*=\s*LifetimeUpdate\s+ModuleTag_LifetimeUpdate.*?^[ \t]*End[ \t]*\r?\n'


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


def obj(t, name):
    m = re.search(r'(?m)^Object\s+' + re.escape(name) + r'[ \t]*\r?$', t)
    assert m, name
    e = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():])
    return t[m.start(): m.start() + e.end()]


def permanent_copy(t, src, name):
    o = obj(t, src)
    o = sub(r'(?m)^Object ' + src + r'[ \t]*(\r?)$', 'Object ' + name + r'\1', o)
    o = sub(NOLIFE, '', o)
    assert 'LifetimeUpdate' not in o
    o = re.sub(r'(?m)^(\s*KindOf\s*=[^\r\n]*?)[ \t]+SUMMONED\b', r'\1', o)
    return o


# --- 1. Dain: already has a respawn body, so only the lifetime timer goes
p = 'data/ini/object/goodfaction/units/dwarven/dain.ini'
t = rd(p)
e = nl(t)
dain = permanent_copy(t, 'DwarvenDain', 'DwarvenDainHero')
dain = sub(r'(?m)^(\s*BuildTime\s*=\s*GIMLI_BUILDTIME)[ \t]*(\r?)$', lambda q: q.group(1) + q.group(2) + '\n    MaxSimultaneousOfType = 1' + q.group(2), dain)
put(p, t.rstrip() + e + e + '; --- added: buildable Dain ---' + e + dain + e)

# --- 2. Wyrm: permanent copy with a price and a respawn dummy
p = 'data/ini/object/evilfaction/evilfactionunits.ini'
t = rd(p)
e = nl(t)
wyrm = permanent_copy(t, 'Wyrm', 'WyrmHero')
wyrm = sub(r'(?m)^(\s*)Side\s*=\s*Harad[ \t]*(\r?)$',
           lambda q: e.join([q.group(1) + 'Side = Mordor', q.group(1) + 'BuildCost = 6000', q.group(1) + 'BuildTime = 60',
                             q.group(1) + 'ReviveText = CONTROLBAR:WyrmHeroRevive', q.group(1) + 'MaxSimultaneousOfType = 1']) + q.group(2), wyrm)
wyrm = re.sub(r'End[ \t]*\r?$', '', wyrm).rstrip(' \t') + e.join([
    '  Behavior = CreateObjectDie ModuleTag_MakeWyrmHeroEggDummy', '    CreationList = OCL_WyrmHeroEggDummy', '  End', 'End'])
dummy = ['Object WyrmHeroEggDummy', '  Draw = W3DScriptedModelDraw ModuleTag_Draw', '    DefaultModelConditionState', '      Model = None',
         '    End', '  End', '  KindOf = INERT IMMOBILE UNATTACKABLE', '  Body = RespawnBody ModuleTag_RespawnBody',
         '    CheerRadius = EMOTION_CHEER_RADIUS', '    MaxHealth = 1', '    PermanentlyKilledByFilter = NONE', '    DodgePercent = HERO_DODGE_PERCENT', '  End',
         '  Behavior = RespawnUpdate ModuleTag_RespawnUpdate', '    DeathAnim = DYING', '    DeathAnimationTime = 1000', '    RespawnAnim = LEVELED',
         '    RespawnAnimationTime = 2000', '    AutoRespawnAtObjectFilter = NONE +CASTLE_KEEP', '    ButtonImage = HIWyrm',
         '    RespawnAsTemplate = WyrmHero', '    RespawnRules = AutoSpawn:No Cost:3500 Time:60000 Health:100%', '  End',
         '  Behavior = LifetimeUpdate ModuleTag_HatchTrigger', '    MinLifetime = 0.0', '    MaxLifetime = 0.0', '  End', 'End', '']
put(p, t.rstrip() + e + e + '; --- added: buildable Wyrm ---' + e + wyrm + e + e + e.join(dummy))

p = 'data/ini/objectcreationlist.ini'
t = rd(p)
e = nl(t)
put(p, t.rstrip() + e + e + e.join(['ObjectCreationList OCL_WyrmHeroEggDummy', '  CreateObject', '    ObjectNames = WyrmHeroEggDummy',
                                   '    IgnoreCommandPointLimit = Yes', '    Disposition = LIKE_EXISTING', '  End', 'End', '']))

# --- 3. experience levels follow the originals
p = 'data/ini/experiencelevels.ini'
t = rd(p)
t, k1 = re.subn(r'(?m)^(\s*TargetNames\s*=[^\r\n]*\bDwarvenDain)\b', r'\1 DwarvenDainHero', t)
t, k2 = re.subn(r'(?m)^(\s*TargetNames\s*=[^\r\n]*\bWyrm)\b(?!Hero)', r'\1 WyrmHero WyrmHeroEggDummy', t)
assert k1 >= 1 and k2 >= 1, (k1, k2)
put(p, t)

# --- 4. hero lists
p = 'data/ini/playertemplate.ini'
t = rd(p)
for faction, old, new in (('FactionRohan', 'RohanEowyn', 'DwarvenDainHero'), ('FactionMordor', 'MordorMouthofSauron', 'WyrmHero')):
    a = t.index('PlayerTemplate ' + faction)
    b = t.index('\nEnd', a)
    blk = t[a:b]
    assert len(re.findall(r'\b' + old + r'\b', blk)) == 1 and new not in blk, (faction, old)
    t = t[:a] + re.sub(r'\b' + old + r'\b', new, blk) + t[b:]
put(p, t)

# --- 5. string
p = 'data/lotr.str'
t = rd(p)
e = nl(t)
put(p, t.rstrip() + e + e + e.join(['CONTROLBAR:WyrmHeroRevive', '"Summon the Wyrm"', 'End', '']) + e)

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed:', ', '.join(sorted(repl)))
print('check', big.check(DST, 3767))
