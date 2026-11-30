"""Version 37, applied on top of ExtendedEdition_v36.big.

  Two new buildings for the outside plots: the Hall of Heroes (good factions) and the Hall of Captains (evil).
  They sell the characters that never got a place in a keep. A hall hero is a copy of the original object
  with an ordinary body and no respawn module: a fallen hero does not take a revive slot in the keep
  (there are only eight), he is simply bought again. Prices are about a third lower than the originals.

    good: Elfhelm, Erkenbrand, Hama, Dain, Pippin, Ash Ent
    evil: Gollum, Gothmog on foot, Mouth of Sauron, Black Rider, small spider

Usage: python3 -I stage37.py <v36.big> <v37.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
_, ents = big.read_index(SRC)
names = {n.lower(): n for n, o, s in ents}
cache = {}
E = '\r\n'
HEAD = re.compile(r'(Object|ChildObject)[ \t]+\S+')


def rd(key):
    key = key.lower()
    if key not in cache:
        cache[key] = big.read_file(SRC, names[key]).decode('latin-1').replace('\r\r\n', '\r\n')
    return cache[key]


def wr(key, text):
    cache[key.lower()] = text


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


OBJ = {}
for low in names:
    if low.startswith('data\\ini\\object') and low.endswith('.ini'):
        for nm in re.findall(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)', rd(low)):
            OBJ.setdefault(nm, low)


def obj_text(name):
    """Lines of an object, header to its real last End (the last End before the next object header)."""
    L = rd(OBJ[name]).split(E)
    heads = [i for i, l in enumerate(L) if HEAD.match(l)]
    h = next(i for i in heads if L[i].split()[1] == name)
    nxt = min([i for i in heads if i > h] + [len(L)])
    end = max(i for i in range(h, nxt) if re.match(r'[ \t]*End[ \t]*(;.*)?$', L[i], re.I))
    return L[h:end + 1]


def cut_blocks(lines, head_pat):
    """Remove nested blocks whose first line matches head_pat; a block ends at the next 'End' with the same indent."""
    out, i, cut = [], 0, []
    while i < len(lines):
        m = re.match(r'([ \t]*)' + head_pat, lines[i])
        if m:
            j = i + 1
            while not re.match(re.escape(m.group(1)) + r'End[ \t]*(;.*)?$', lines[j], re.I):
                j += 1
            cut.append(lines[i:j + 1])
            i = j + 1
        else:
            out.append(lines[i])
            i += 1
    return out, cut


def first(lines, key):
    for l in lines:
        m = re.match(r'\s*' + key + r'\s*=\s*([^;]*)', l)
        if m:
            return m.group(1).strip()
    return None


def hall_copy(orig, new, cost, hero=True):
    L = obj_text(orig)
    assert L[0].split()[0] == 'Object', orig
    L[0] = 'Object ' + new
    L, bodies = cut_blocks(L, r'Body\s*=\s*RespawnBody\b')
    L, resp = cut_blocks(L, r'Behavior\s*=\s*RespawnUpdate\b')
    assert len(bodies) <= 1 and len(resp) <= 1, orig
    if bodies:
        keep = [l for l in bodies[0] if re.match(r'\s*(MaxHealth|MaxHealthDamaged|MaxHealthReallyDamaged|RecoveryTime|InitialHealth)\s*=', l)]
        assert keep, (orig, bodies[0])
        k = next(i for i, l in enumerate(L) if re.match(r'\s*KindOf\s*=', l))
        L[k + 1:k + 1] = ['  Body = ActiveBody ModuleTag_HallBody'] + ['    ' + l.strip() for l in keep] + ['  End']
    L, crates = cut_blocks(L, r'Behavior\s*=\s*\w*Crate\w*\b')           # Gollum must not drop the Ring when bought
    L = [l for l in L if not re.match(r'\s*(BuildCost|MaxSimultaneousOfType|ReviveText)\s*=', l)]
    L[1:1] = ['  BuildCost = %d' % cost, '  MaxSimultaneousOfType = 1'] + ([] if first(L, 'BuildTime') else ['  BuildTime = 40'])
    key = OBJ[orig]
    wr(key, rd(key).rstrip() + E + E + '; --- added: %s for the hero halls (no respawn, bought again when lost)' % orig + E + E.join(L) + E)
    OBJ[new] = key
    if hero:
        t = rd(XP)
        t, k = re.subn(r'(?m)^(\s*TargetNames\s*=[^\r\n;]*\b' + orig + r'\b[^\r\n;]*?)[ \t]*(;[^\r\n]*)?(\r?)$', lambda q: q.group(1) + ' ' + new + q.group(3), t)
        wr(XP, t)
    else:
        k = 0
    return {'image': first(L, 'ButtonImage'), 'name': first(L, 'DisplayName'), 'levels': k, 'body': bool(bodies), 'respawn': bool(resp), 'crates': len(crates)}


XP, CB, CS, STR = 'data\\ini\\experiencelevels.ini', 'data\\ini\\commandbutton.ini', 'data\\ini\\commandset.ini', 'data\\lotr.str'
buttons, strings, report = [], [], []


def unit_button(btn, obj, image, label, tip='CONTROLBAR:ToolTipHallHero'):
    buttons.append(E.join(['CommandButton ' + btn, '  Command = UNIT_BUILD', '  Object = ' + obj, '  Options = CANCELABLE', '  TextLabel = ' + label,
                           '  ButtonImage = ' + image, '  ButtonBorderType = BUILD', '  DescriptLabel = ' + tip, '  Radial = Yes', '  InPalantir = Yes',
                           '  ShowProductionCount = Yes', 'End', '']))


# ---------------------------------------------------------------- the characters
GOOD = [('RohanElfhelm', 600), ('RohanErkenbrand', 800), ('RohanHama', 800), ('DwarvenDainHero', 1500), ('RohanPippin', 300)]
EVIL = [('NeutralGollum', 500), ('MordorMouthofSauron', 800)]
sets = {'Good': [], 'Evil': []}
for group, heroes in (('Good', GOOD), ('Evil', EVIL)):
    for orig, cost in heroes:
        new = orig + 'Hall'
        info = hall_copy(orig, new, cost)
        assert info['image'] and info['name'], (orig, info)
        unit_button('Command_Hall' + orig, new, info['image'], info['name'])
        sets[group].append('Command_Hall' + orig)
        report.append((new, cost, info))

# the Black Rider: not a hero in the files, but it carries a respawn body
info = hall_copy('MordorRingWraith', 'MordorRingWraithHall', 700, hero=True)
unit_button('Command_HallMordorRingWraith', 'MordorRingWraithHall', info['image'], info['name'])
report.append(('MordorRingWraithHall', 700, info))

# Gothmog on foot: a campaign object without price or portrait
key = OBJ['MordorGothmog']
wr(key, rd(key).rstrip() + E + E + E.join(['; --- added: Gothmog on foot for the hall of captains', 'ChildObject MordorGothmogHall MordorGothmog', '  BuildCost = 1200',
                                         '  BuildTime = 40', '  CommandPoints = 10', '  MaxSimultaneousOfType = 1', 'End', '']))
warg = first(obj_text('MordorGothmogOnWarg'), 'ButtonImage')
unit_button('Command_HallMordorGothmog', 'MordorGothmogHall', warg, first(obj_text('MordorGothmog'), 'DisplayName'))

# the small spider
key = OBJ['MinorSpider']
wr(key, rd(key).rstrip() + E + E + E.join(['; --- added: a small spider for the hall of captains', 'ChildObject MinorSpiderHall MinorSpider', '  BuildCost = 150',
                                         '  BuildTime = 15', '  CommandPoints = 5', 'End', '']))
spider = re.search(r'(?ms)^CommandButton Command_ConstructGiantSpider[ \t]*\r?\n.*?^End', rd(CB)).group(0)
unit_button('Command_HallMinorSpider', 'MinorSpiderHall', re.search(r'ButtonImage\s*=\s*(\S+)', spider).group(1), first(obj_text('MinorSpider'), 'DisplayName'),
            tip='CONTROLBAR:ToolTipHallSpider')

assert re.search(r'(?m)^CommandButton Command_ConstructEntAsh\b', rd(CB))
sets['Good'].append('Command_ConstructEntAsh')
sets['Evil'][1:1] = ['Command_HallMordorGothmog']
sets['Evil'] += ['Command_HallMordorRingWraith', 'Command_HallMinorSpider']

# ---------------------------------------------------------------- the two buildings
# good: a copy of the Bree-land tavern without the modules that would swap its menu when it ranks up
L = obj_text('EriadorPrancingPony')
L[0] = 'Object HeroHallGood'
L, cut = cut_blocks(L, r'Behavior\s*=\s*CommandSetUpgrade\b')
assert len(cut) == 2
L = [re.sub(r'^(\s*CommandSet\s*=\s*)\S+', r'\g<1>HeroHallGoodCommandSet', l) for l in L]
L = [re.sub(r'^(\s*DisplayName\s*=\s*)\S+', r'\g<1>OBJECT:HeroHallGood', l) for l in L]
L = [re.sub(r'^(\s*BuildCost\s*=\s*)\S+', r'\g<1>1000', l) for l in L]
assert sum('HeroHallGoodCommandSet' in l for l in L) == 1 and sum('OBJECT:HeroHallGood' in l for l in L) == 1
key = OBJ['EriadorPrancingPony']
wr(key, rd(key).rstrip() + E + E + '; --- added: hall of heroes (good factions)' + E + E.join(L) + E)
# evil: the goblin lair with another menu, the way the creature lair was made
key = OBJ['MordorGoblinLair']
wr(key, rd(key).rstrip() + E + E + E.join(['; --- added: hall of captains (evil factions)', 'ChildObject HeroHallEvil MordorGoblinLair', '  BuildCost = 1000',
                                         '  DisplayName = OBJECT:HeroHallEvil', '  CommandSet = HeroHallEvilCommandSet', 'End', '']))

t = rd(CB)
for side, src_btn in (('Good', 'Command_UnpackExplicitTavernGood'), ('Evil', 'Command_UnpackExplicitCreatureLair')):
    b = re.search(r'(?ms)^CommandButton ' + src_btn + r'[ \t]*\r?\n.*?^End', t).group(0)
    b = b.replace(src_btn, 'Command_UnpackExplicitHeroHall' + side, 1)
    b = sub(r'(?m)^(\s*Object\s*=\s*)\S+', r'\g<1>HeroHall' + side, b)
    b = sub(r'(?m)^(\s*TextLabel\s*=\s*)\S+', r'\g<1>CONTROLBAR:ConstructHeroHall' + side, b)
    b = sub(r'(?m)^(\s*DescriptLabel\s*=\s*)\S+', r'\g<1>CONTROLBAR:ToolTipConstructHeroHall' + side, b)
    buttons.append(b + E)
assert not any(re.search(r'(?m)^CommandButton ' + re.escape(x.split()[1].strip()) + r'\b', t) for x in buttons)
wr(CB, t.rstrip() + E + E + E.join(buttons))

t = rd(CS)
plots = []
for plot, side in (('RohanEconomyPlotCommandSet', 'Good'), ('GondorEconomyPlotCommandSet', 'Good'), ('ElvesEconomyPlotCommandSet', 'Good'),
                   ('MordorEconomyPlotCommandSet', 'Evil'), ('IsengardEconomyPlotCommandSet', 'Evil'), ('HaradEconomyPlotCommandSet', 'Evil'),
                   ('DeepEconomyPlotCommandSet', 'Evil')):
    a = re.search(r'(?m)^CommandSet ' + plot + r'[ \t]*\r?$', t).start()
    b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).start() + a
    slot = max(int(x) for x in re.findall(r'(?m)^\s*(\d+)\s*=', t[a:b])) + 1
    t = t[:b] + '  %d = Command_UnpackExplicitHeroHall%s' % (slot, side) + E + t[b:]
    plots.append('%s slot %d' % (plot, slot))
for side in ('Good', 'Evil'):
    rows = ['  %d = %s' % (i + 1, b) for i, b in enumerate(sets[side] + ['Command_Sell'])]
    t = t.rstrip() + E + E + E.join(['CommandSet HeroHall%sCommandSet' % side] + rows + ['End', ''])
wr(CS, t)

s = rd(STR)
se = '\r\n' if '\r\n' in s else '\n'
pairs = [('OBJECT:HeroHallGood', 'Hall of Heroes'), ('OBJECT:HeroHallEvil', 'Hall of Captains'),
         ('CONTROLBAR:ConstructHeroHallGood', 'Hall of Heroes'), ('CONTROLBAR:ConstructHeroHallEvil', 'Hall of Captains'),
         ('CONTROLBAR:ToolTipConstructHeroHallGood', 'Recruits Elfhelm, Erkenbrand, Hama, Dain, Pippin and Ash Ents'),
         ('CONTROLBAR:ToolTipConstructHeroHallEvil', 'Recruits Gollum, Gothmog, the Mouth of Sauron, a Black Rider and spiders'),
         ('CONTROLBAR:ToolTipHallHero', 'Recruit this hero. \\n A fallen hero is not revived in the keep: recruit him here again.'),
         ('CONTROLBAR:ToolTipHallSpider', 'Recruit a spider')]
for k, v in pairs:
    assert not re.search(r'(?m)^' + re.escape(k) + r'[ \t]*\r?$', s), k
wr(STR, s.rstrip() + se + se + se.join(x for k, v in pairs for x in (k, '"' + v + '"', 'END', '')) + se)

repl = {k: v.encode('latin-1') for k, v in cache.items() if v != big.read_file(SRC, names[k]).decode('latin-1')}
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
for r in report:
    print('  %-24s cost %5d %s' % r)
print('  menus:', sets)
print('  plots:', plots)
print('check', big.check(DST, len(ents)))
