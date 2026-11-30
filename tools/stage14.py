"""Version 14, applied on top of ExtendedEdition_v13.big.

  1. Faction and button names back to plain English: the game cannot show Cyrillic from lotr.str.
  2. Gondor gets a second eagle (replaces Pippin: the keep has eight working hero slots).
  3. Hero eagles can carry the player's own heroes in their claws.
  4. Creature lair (goblins, cave troll, wargs) can be built on outside economy plots by the evil factions.

Usage: python3 -I stage14.py <dir with text files extracted from v13> <v13.big> <v14.big>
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


# --- 1. strings
p = 'data/lotr.str'
t = rd(p)
NAMES = {
    'INI:FactionWinged': 'Winged', 'UPGRADE:WingedFaction': 'Winged', 'SIDE:Winged': 'Winged', 'LWA:Winged': 'Winged',
    'LWA:WingedArmy': 'Winged Army',
    'INI:FactionIstari': 'Wizards and Ents', 'UPGRADE:IstariFaction': 'Wizards and Ents', 'SIDE:Istari': 'Wizards and Ents',
    'LWA:Istari': 'Wizards and Ents', 'LWA:IstariArmy': 'Army of Wizards and Ents',
    'CONTROLBAR:BalrogHeroRevive': 'Summon the Balrog', 'CONTROLBAR:EagleHeroRevive': 'Call a Great Eagle',
    'CONTROLBAR:ShelobHeroRevive': 'Summon Shelob', 'CONTROLBAR:DeadKingHeroRevive': 'Summon the King of the Dead',
}
for label, text in NAMES.items():
    t = sub(r'(?m)^(' + re.escape(label) + r'[ \t]*\r?\n)"[^"\r\n]*"', lambda q, text=text: q.group(1) + '"' + text + '"', t)
# The original file has a few Latin-1 accents (Nazgul, Lhun, copyright sign); only the added tail must be plain ASCII.
tail = t[t.index('CONTROLBAR:BalrogHeroRevive'):]
assert not re.search(r'[\x80-\xff]', tail), 'non-ASCII text left in the added strings'
put(p, t)

# --- 2. Gondor heroes
p = 'data/ini/playertemplate.ini'
t = rd(p)
a = t.index('PlayerTemplate FactionGondor')
b = t.index('\nEnd', a)
heroes = 'GondorGandalf GondorBoromir GondorFaramir GondorAragorn ElvenGaladrielHero DeadKingHero GondorGwaihirHero1 GondorGwaihirHero2'
t = t[:a] + sub(r'(?m)^(\s*BuildableHeroesMP\s*=\s*)[^\r\n]*?(\r?)$', lambda q: q.group(1) + heroes + q.group(2), t[a:b]) + t[b:]
put(p, t)

# --- 3. eagles carry own heroes
p = 'data/ini/object/goodfaction/units/gondor/gwaihir.ini'
t = rd(p)
e = nl(t)
ko = re.search(r'(?m)^Object GondorGwaihir[ \t]*\r?$.*?^\s*KindOf\s*=\s*([^\r\n]*)', t, re.S).group(1).split()
ko = ' '.join(k for k in ko if k != 'NO_FREEWILL_ENTER')   # with it, the player's units may not walk in
extra = ['  KindOf = ' + ko + ' TRANSPORT', '  CommandSet = GwaihirHeroCommandSet',
         '  Behavior = TransportContain TransportContainModuleTag', '    ObjectStatusOfContained = UNSELECTABLE UNATTACKABLE',
         '    PassengerFilter = ANY +INFANTRY +HULK +CAVALRY +GRAB_AND_DROP +HERO -PORTER', '    Slots = 1', '    ShowPips = No',
         '    CanGrabStructure = Yes', '    AllowEnemiesInside = Yes', '    AllowNeutralInside = Yes', '    AllowAlliesInside = Yes',
         '    DamagePercentToUnits = 0%', '    KillPassengersOnDeath = No',
         '    PassengerBonePrefix = PassengerBone:B_Passenger KindOf:GRAB_AND_DROP',
         '    PassengerBonePrefix = PassengerBone:B_Passenger KindOf:HERO',
         '    GrabWeapon = FellbeastGrabWeapon', '    FireGrabWeaponOnVictim = No', '    ReleaseSnappyness = 0.05', '  End']
for i in (1, 2, 3):
    m = re.search(rf'(?m)^ChildObject GondorGwaihirHero{i} GondorGwaihir[ \t]*\r?$', t)
    assert m
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).start() + m.start()
    assert 'TransportContain' not in t[m.start():end]
    t = t[:end] + e.join(extra + ['']) + t[end:]
put(p, t)

# --- 4. creature lair on outside plots
p = 'data/ini/object/evilfaction/goblins/goblinbuildings.ini'
t = rd(p)
e = nl(t)
assert re.search(r'(?m)^Object MordorGoblinLair[ \t]*\r?$', t)
put(p, t.rstrip() + e + e + '; --- added: creature lair for outside economy plots ---' + e + e.join([
    'ChildObject CreatureLairOutCamp MordorGoblinLair', '  BuildCost = 800', '  CommandSet = CreatureLairCommandSet', 'End', '']))

p = 'data/ini/commandbutton.ini'
t = rd(p)
e = nl(t)
m = re.search(r'(?m)^CommandButton Command_UnpackExplicitMordorGoblinLair[ \t]*\r?$', t)
end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
btn = t[m.start():end].replace('Command_UnpackExplicitMordorGoblinLair', 'Command_UnpackExplicitCreatureLair', 1)
btn = sub(r'(Object\s*=\s*)MordorGoblinLair', r'\1CreatureLairOutCamp', btn)
for b in ('Command_ConstructMordorGoblinFighterHorde', 'Command_ConstructMordorGoblinArcherHorde', 'Command_ConstructMordorCaveTroll',
          'Command_ConstructDolGuldurWargHorde', 'Command_Sell'):
    assert re.search(r'(?m)^CommandButton ' + b + r'[ \t]*\r?$', t), b
put(p, t.rstrip() + e + e + btn + e)

p = 'data/ini/commandset.ini'
t = rd(p)
e = nl(t)
for name, slot in (('MordorEconomyPlotCommandSet', 3), ('IsengardEconomyPlotCommandSet', 3), ('HaradEconomyPlotCommandSet', 3),
                   ('DeepEconomyPlotCommandSet', 4)):
    a = t.index('CommandSet ' + name)
    b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).start() + a
    assert not re.search(rf'(?m)^\s*{slot}\s*=', t[a:b]), (name, slot)
    t = t[:b] + f'  {slot} = Command_UnpackExplicitCreatureLair' + e + t[b:]
t = t.rstrip() + e + e + e.join([
    'CommandSet CreatureLairCommandSet', '  1 = Command_ConstructMordorGoblinFighterHorde', '  2 = Command_ConstructMordorGoblinArcherHorde',
    '  3 = Command_ConstructMordorCaveTroll', '  4 = Command_ConstructDolGuldurWargHorde', '  6 = Command_Sell', 'End', '',
    'CommandSet GwaihirHeroCommandSet', '  1 = Command_Guard', '  2 = Command_GiantEagleSwoop', '  3 = Command_TransportEvacuate',
    ' 12 = Command_GuardUnit', ' 13 = Command_AttackMove', ' 14 = Command_Stop', ' 15 = Command_Guard', 'End', ''])
put(p, t)

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed:', ', '.join(sorted(repl)))
print('check', big.check(DST, 3767))
