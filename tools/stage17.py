"""Version 17, applied on top of ExtendedEdition_v16.big.

  2.  Giant spiders in the creature lair.
  3.  Ringwraiths on foot as a Mordor unit (orc pit).
  4.  Gil-galad for the Elves.   5. Frodo for Wizards and Ents.   6. Shagrat for the Evil Men.
  7.  New faction: Dwarves (Rohan-style base, Dain and Gimli, dwarven barracks).
  8.  Bree-land tavern on outside plots for the good factions.
  9.  Five experience levels for Shelob, the Wyrm and the King of the Dead.
  10. The King of the Dead frightens nearby enemies and encourages nearby allies.
  (1. Grond needs no change: it is already in Mordor's siege works at building rank 3.)

Usage: python3 -I stage17.py <dir with text files extracted from v16> <v16.big> <v17.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

BASE, SRC, DST = sys.argv[1], sys.argv[2], sys.argv[3]
cache, changed = {}, set()
PT = 'data/ini/playertemplate.ini'
CS = 'data/ini/commandset.ini'
CB = 'data/ini/commandbutton.ini'
STR = 'data/lotr.str'


def rd(p):
    if p not in cache:
        cache[p] = open(os.path.join(BASE, p), 'rb').read().decode('latin-1')
    return cache[p]


def put(p, t):
    cache[p] = t
    changed.add(p)


def nl(t):
    return '\r\n' if '\r\n' in t else '\n'


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


def span(t, kind, name):
    m = re.search(r'(?m)^' + kind + r'[ \t]+' + re.escape(name) + r'\b[^\n]*$', t)
    assert m, name
    e = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():])
    return m.start(), m.start() + e.end()


def append(p, lines, note=None):
    t = rd(p)
    e = nl(t)
    put(p, t.rstrip() + e + e + (('; --- added: ' + note + ' ---' + e) if note else '') + e.join(lines) + e)


def before_end(t, kind, name, lines):
    a, b = span(t, kind, name)
    o = t[a:b]
    i = re.search(r'End[ \t]*\r?$', o).start()
    return t[:a] + o[:i] + nl(t).join(lines + ['']) + o[i:] + t[b:]


def button_copy(src, new, edits, drop_upgrade=False):
    """Append a copy of command button src named new; edits is a list of (regex, replacement)."""
    t = rd(CB)
    a, b = span(t, 'CommandButton', src)
    blk = t[a:b].replace('CommandButton ' + src, 'CommandButton ' + new, 1)
    if drop_upgrade:
        blk = re.sub(r'(?m)^[ \t]*NeededUpgrade[ \t]*=[^\r\n]*\r?\n', '', blk)
        blk = re.sub(r'(?m)^([ \t]*Options[ \t]*=[^\r\n]*?)[ \t]*\bNEED_UPGRADE\b', r'\1', blk)
        blk = re.sub(r'(?m)^[ \t]*Options[ \t]*=[ \t]*\r?\n', '', blk)
        assert 'NEED_UPGRADE' not in blk and 'NeededUpgrade' not in blk
    for pat, new_text in edits:
        blk = sub(pat, new_text, blk)
    append(CB, [blk])


def set_slot(name, slot, button):
    t = rd(CS)
    a, b = span(t, 'CommandSet', name)
    blk = t[a:b]
    assert not re.search(rf'(?m)^[ \t]*{slot}[ \t]*=', blk), (name, slot)
    i = re.search(r'End[ \t]*\r?$', blk).start()
    put(CS, t[:a] + blk[:i] + f'  {slot} = {button}' + nl(t) + blk[i:] + t[b:])


def add_hero(faction, hero):
    t = rd(PT)
    a = t.index('PlayerTemplate ' + faction)
    b = t.index('\nEnd', a)
    m = re.search(r'(?m)^\s*BuildableHeroesMP\s*=\s*([^\r\n]*)', t[a:b])
    assert hero not in m.group(1).split() and len(m.group(1).split()) < 8, (faction, m.group(1))
    put(PT, t[:a] + sub(r'(?m)^(\s*BuildableHeroesMP\s*=[^\r\n]*?)[ \t]*(\r?)$', lambda q: q.group(1) + ' ' + hero + q.group(2), t[a:b]) + t[b:])


def strings(pairs):
    lines = []
    for label, text in pairs:
        assert label not in rd(STR), label
        lines += [label, '"' + text + '"', 'END', '']
    append(STR, lines)


def levels(prefix, names, award, decal, need, modifier):
    out = []
    for i, req in enumerate(need, 1):
        out += [f'ExperienceLevel {prefix}Level{i}', f'  TargetNames = {names}', f'  RequiredExperience = {req}', f'  ExperienceAward = {award}']
        if i > 1:
            out += [f'  AttributeModifiers = {modifier}', '  LevelUpFx = FX:GandalfLevelUp1FX']
        out += [f'  Rank = {i}', '  SelectionDecal', f'    Texture = {decal}', '    Style = SHADOW_ALPHA_DECAL', '    OpacityMin = 50%',
                '    OpacityMax = 100%', '    MinRadius = 60', '    MaxRadius = 200', '    MaxSelectedUnits = 10', '  End', 'End', '']
    return out


# ---------------------------------------------------------------- 2. giant spiders in the creature lair
append('data/ini/object/neutral/giantspider.ini',
       ['ChildObject GiantSpiderBuildable GiantSpider', '  BuildCost = 600', '  BuildTime = 30', '  CommandPoints = 10', 'End', ''],
       'buildable giant spider')
button_copy('Command_ConstructMordorCaveTroll', 'Command_ConstructGiantSpider', [
    (r'(Object\s*=\s*)MordorCaveTroll', r'\1GiantSpiderBuildable'), (r'(TextLabel\s*=\s*)\S+', r'\1CONTROLBAR:ConstructGiantSpider'),
    (r'(DescriptLabel\s*=\s*)\S+', r'\1CONTROLBAR:ToolTipBuildGiantSpider'), (r'(ButtonImage\s*=\s*)\S+', r'\1HIShelob')])
set_slot('CreatureLairCommandSet', 5, 'Command_ConstructGiantSpider')

# ---------------------------------------------------------------- 3. ringwraith on foot as a plain Mordor unit
p = 'data/ini/object/evilfaction/evilfactionunits.ini'
t = rd(p)
e = nl(t)
a, b = span(t, 'Object', 'MordorRingWraith')
o = t[a:b].replace('Object MordorRingWraith', 'Object MordorRingWraithUnit', 1)
# an ordinary body and no respawn: otherwise every dead wraith would queue in the keep's eight hero slots
o = sub(r'(Body\s*=\s*)RespawnBody', r'\1ActiveBody', o)
o = re.sub(r'(?m)^[ \t]*PermanentlyKilledByFilter[^\r\n]*\r?\n', '', o)
o = sub(r'(?ms)^[ \t]*Behavior\s*=\s*RespawnUpdate\s+ModuleTag_RespawnUpdate.*?^[ \t]*End[ \t]*\r?\n', '', o)
o = sub(r'(?m)^(\s*BuildCost\s*=\s*)1000', r'\g<1>1500', o)
o = sub(r'(?m)^(\s*CommandPoints\s*=\s*)0', lambda q: q.group(1) + '15' + e + '  MaxSimultaneousOfType = 3', o)
assert 'Respawn' not in o
put(p, t.rstrip() + e + e + '; --- added: ringwraith on foot as a unit ---' + e + o + e)
button_copy('Command_ConstructMordorCaveTroll', 'Command_ConstructMordorRingWraithUnit', [
    (r'(Object\s*=\s*)MordorCaveTroll', r'\1MordorRingWraithUnit'), (r'(TextLabel\s*=\s*)\S+', r'\1CONTROLBAR:ConstructRingWraithUnit'),
    (r'(DescriptLabel\s*=\s*)\S+', r'\1CONTROLBAR:ToolTipBuildRingWraithUnit'), (r'(ButtonImage\s*=\s*)\S+', r'\1HIWitchKing')])
for cs_name in ('MordorOrcPitCommandSet', 'MordorOrcPitRank2CommandSet', 'MordorOrcPitRank3CommandSet'):
    set_slot(cs_name, 8, 'Command_ConstructMordorRingWraithUnit')

# ---------------------------------------------------------------- 4-6. heroes into factions with free slots
add_hero('FactionElves', 'ElvenGilGalad')
add_hero('FactionIstari', 'RohanFrodo')
add_hero('FactionHarad', 'MordorShagrat')

# ---------------------------------------------------------------- 8. Bree-land tavern on outside plots, good factions
button_copy('Command_UnpackExplicitElvesPrancingPony', 'Command_UnpackExplicitTavernGood', [], drop_upgrade=True)
set_slot('RohanEconomyPlotCommandSet', 3, 'Command_UnpackExplicitTavernGood')      # Rohan, Wizards and Ents, Dwarves
append(CS, ['CommandSet GondorEconomyPlotCommandSet', '  1 = Command_UnpackEconomyPlot', '  2 = Command_UnpackExplicitTavernGood', 'End', ''])
p = 'data/ini/object/civilian/civilianbuildings.ini'
t = rd(p)
flags = re.findall(r'(?m)^Object[ \t]+(EconomyPlotFlag\w*)', t)
assert len(flags) >= 9, flags
for f in flags:
    t = before_end(t, 'Object', f, ['    Behavior = CommandSetUpgrade ModuleTag_commandSetGondorTavern', '        TriggeredBy = Upgrade_GondorFaction',
                                    '        CommandSet = GondorEconomyPlotCommandSet', '    End'])
put(p, t)

# ---------------------------------------------------------------- 7. Dwarves faction on Rohan bases
SIDE, TMPL, BASE_SIDE, UPG = 'Dwarves', 'FactionDwarves', 'Rohan', 'Upgrade_DwarvesFaction'
append('data/ini/upgrade.ini', ['Upgrade ' + UPG, '  DisplayName = UPGRADE:DwarvesFaction', '  Type = PLAYER', 'End', ''])
t = rd(PT)
e = nl(t)
a = t.index('PlayerTemplate FactionRohan')
b = t.index('End', t.index('SpellStoreMaximumPowerLabel', a)) + 3
blk = t[a:b]
blk = sub(r'PlayerTemplate FactionRohan', 'PlayerTemplate ' + TMPL, blk)
blk = sub(r'(?m)^(\s*Side\s*=\s*)Rohan', r'\g<1>' + SIDE, blk)
blk = sub(r'(?m)^(\s*PreferredColor\s*=\s*).*?(\r?)$', r'\g<1>R:200 G:120 B:40\2', blk)
blk = sub(r'(?m)^(\s*DisplayName\s*=\s*)INI:FactionRohan', r'\g<1>INI:' + TMPL, blk)
blk = sub(r'(?m)^(\s*InitialUpgrades\s*=[^\r\n]*?)[ \t]*(\r?)$', r'\1 ' + UPG + r'\2', blk)
blk = sub(r'(?m)^(\s*BuildableHeroesMP\s*=\s*)[^\r\n]*?(\r?)$', r'\1DwarvenDainHero RohanGimli\2', blk)
ia = t.index('PlayerTemplate FactionIstari')
ib = t.index('End', t.index('SpellStoreMaximumPowerLabel', ia)) + 3
put(PT, t[:ib] + e + e + blk + t[ib:])

ns = nc = 0
for p in ('data/ini/object/civilian/civilianbuildings.ini', 'data/ini/object/system/system.ini'):
    t = rd(p)

    def dup(m):
        return m.group(0) + ('\r\n' if m.group(0).endswith('\r') else '\n') + m.group(1) + SIDE + m.group(2)
    t, k1 = re.subn(r'(?m)^([ \t]*SidesAllowed[ \t]*=[ \t]*)Rohan\b([^\n]*)$', dup, t)
    t, k2 = re.subn(r'(?m)^([ \t]*CastleToUnpackForFaction[ \t]*=[ \t]*)Rohan\b([^\n]*)$', dup, t)
    ns += k1
    nc += k2
    put(p, t)
assert ns >= 40 and nc >= 40, (ns, nc)

p = 'data/ini/object/goodfaction/goodfactionbuildings.ini'
t = rd(p)
e = nl(t)
for fobj, tag in (('RohanBuildingFoundation', 'DwarvesPlot'), ('RohanCampBuildingFoundation', 'DwarvesCampPlot')):
    a, b = span(t, 'Object', fobj)
    o = t[a:b]
    i = o.rindex('Body =')
    o = o[:i] + e.join(['Behavior = CommandSetUpgrade ModuleTag_' + tag, '    TriggeredBy = ' + UPG,
                        '    CommandSet = DwarvesFoundationCommandSet', '  End', '  ']) + o[i:]
    t = t[:a] + o + t[b:]
put(p, t)

# the barracks of the Dwarves faction offers every dwarf unit without waiting for building ranks
append('data/ini/object/goodfaction/dolamrothbuilding.ini',
       ['ChildObject DwarvesFactionBarracks DwarfBarracks', '  CommandSet = DwarvesFactionBarracksCommandSet', 'End', ''], 'barracks of the Dwarves faction')
button_copy('Command_ConstructSindarLauncherDwarfHorde', 'Command_ConstructLauncherDwarfHordeFree', [], drop_upgrade=True)
button_copy('Command_ConstructDwarvenAdventurerHorde', 'Command_ConstructDwarvenAdventurerHordeFree', [], drop_upgrade=True)
button_copy('Command_ConstructRohanArcherRange', 'Command_ConstructDwarvesFactionBarracks', [
    (r'(Object\s*=\s*)\S+', r'\1DwarvesFactionBarracks'), (r'(TextLabel\s*=\s*)\S+', r'\1CONTROLBAR:ConstructDwarvesBarracks'),
    (r'(DescriptLabel\s*=\s*)\S+', r'\1CONTROLBAR:ToolTipDwarvesBarracks')])
append(CS, ['CommandSet DwarvesFoundationCommandSet', '  1 = Command_ConstructRohanFarm', '  2 = Command_ConstructDwarvesFactionBarracks',
            '  3 = Command_ConstructRohanWell', 'End', '',
            'CommandSet DwarvesFactionBarracksCommandSet', '  1 = Command_ConstructSindarDwarfHorde', '  2 = Command_ConstructLauncherDwarfHordeFree',
            '  3 = Command_ConstructDwarvenAdventurerHordeFree', '  6 = Command_Sell', 'End', ''])
assert re.search(r'(?m)^CommandButton Command_ConstructRohanWell\b', rd(CB))

p = 'data/ini/controlbarscheme.ini'
t = rd(p)
a = t.index('ControlBarScheme Rohan8x6')
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
append(p, [sub(r'(?m)^(\s*Side\s+)Rohan', r'\g<1>' + SIDE, t[a:b].replace('Rohan8x6', SIDE + '8x6', 1))])
p = 'data/ini/victorysystem.ini'
t = rd(p)
a = t.index('FactionVictoryData Rohan')
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
append(p, [t[a:b].replace('FactionVictoryData Rohan', 'FactionVictoryData ' + SIDE, 1)])
p = 'data/ini/eva.ini'
t = rd(p)
t, k = re.subn(r'(?m)^[ \t]*SideSound[ \t]*\r?\n[ \t]*Side[ \t]*=[ \t]*Rohan[ \t]*\r?\n(?:(?![ \t]*End[ \t]*\r?\n).*\n)*?[ \t]*End[ \t]*\r?\n',
               lambda m: m.group(0) + m.group(0).replace('Rohan', SIDE, 1), t)
assert k > 10, k
put(p, t)
p = 'data/ini/mappedimages/handcreated/handcreatedmappedimages.ini'
t = rd(p)
a = t.index('MappedImage ResourceBar_Rohan')
b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
append(p, [t[a:b].replace('ResourceBar_Rohan', 'ResourceBar_' + SIDE, 1)])

# ---------------------------------------------------------------- 9. levels for Shelob, the Wyrm and the King of the Dead
p = 'data/ini/experiencelevels.ini'
t = rd(p)
t = sub(r'(?m)^(\s*TargetNames\s*=\s*MordorShelob) MordorShelobHero MordorShelobHeroEggDummy', r'\1', t)
t = sub(r'(?m)^(\s*TargetNames\s*=\s*Wyrm) WyrmHero WyrmHeroEggDummy', r'\1', t)
put(p, t)
NEED = [1, 150, 400, 800, 1400]
append(p, levels('ShelobHero', 'MordorShelobHero MordorShelobHeroEggDummy', 100, 'HC_decal_hero_evil', NEED, 'BalrogHeroLevelUp')
       + levels('WyrmHero', 'WyrmHero WyrmHeroEggDummy', 300, 'HC_decal_hero_evil', NEED, 'BalrogHeroLevelUp')
       + levels('DeadKingHero', 'DeadKingHero DeadKingHeroEggDummy', 300, 'decal_hero_good', NEED, 'BalrogHeroLevelUp'))
assert 'ModifierList BalrogHeroLevelUp' in rd('data/ini/attributemodifier.ini')

# ---------------------------------------------------------------- 10. King of the Dead: trainable, fear and leadership auras
p = 'data/ini/object/neutral/neutralunits.ini'
t = rd(p)
a, b = span(t, 'Object', 'DeadKingHero')
o = sub(r'(?m)^(\s*IsTrainable\s*=\s*)No', r'\1Yes', t[a:b])
t = t[:a] + o + t[b:]
t = before_end(t, 'Object', 'DeadKingHero', [
    '  Behavior = AttributeModifierAuraUpdate ModuleTag_DeadKingFear', '    StartsActive = Yes', '    BonusName = HeroRadiateFear',
    '    RefreshDelay = 2000', '    Range = 150', '    TargetEnemy = Yes', '    ObjectFilter = ANY +INFANTRY +CAVALRY -HERO', '  End',
    '  Behavior = AttributeModifierAuraUpdate ModuleTag_DeadKingLeadership', '    StartsActive = Yes', '    BonusName = AragornPassiveLeadership',
    '    RefreshDelay = 2000', '    Range = 200', '    ObjectFilter = ANY +INFANTRY +CAVALRY -STRUCTURE -BASE_FOUNDATION -HERO', '  End'])
put(p, t)
for mod in ('HeroRadiateFear', 'AragornPassiveLeadership'):
    assert re.search(r'(?m)^ModifierList ' + mod + r'\b', rd('data/ini/attributemodifier.ini')), mod

# ---------------------------------------------------------------- strings
strings([('CONTROLBAR:ConstructGiantSpider', 'Giant Spider'),
         ('CONTROLBAR:ToolTipBuildGiantSpider', 'Giant spider of Mirkwood \\n Strong vs. infantry'),
         ('CONTROLBAR:ConstructRingWraithUnit', 'Ringwraith'),
         ('CONTROLBAR:ToolTipBuildRingWraithUnit', 'Ringwraith on foot \\n Maximum of 3 at a time'),
         ('CONTROLBAR:ConstructDwarvesBarracks', 'Dwarven Barracks'),
         ('CONTROLBAR:ToolTipDwarvesBarracks', 'Trains dwarven warriors, axe throwers and adventurers'),
         ('INI:FactionDwarves', 'Dwarves'), ('UPGRADE:DwarvesFaction', 'Dwarves'), ('SIDE:Dwarves', 'Dwarves'),
         ('LWA:Dwarves', 'Dwarves'), ('LWA:DwarvesArmy', 'Army of the Dwarves')])

repl = {p.replace('/', '\\').lower(): cache[p].encode('latin-1') for p in changed}
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
for k in sorted(repl):
    print('  ', k)
print('sides', ns, 'castles', nc, 'eva', k, 'economy flags', len(flags))
print('check', big.check(DST, 3767))
