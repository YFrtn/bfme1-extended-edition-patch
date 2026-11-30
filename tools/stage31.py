"""Version 31, applied on top of ExtendedEdition_v30.big. Heroes, bases, flyers, computer players.

  1. Level 10 blows for Aragorn, Boromir, Eomer, Gandalf, Theoden, Eowyn: the ordinary melee attack
     hits everything around the hero and throws enemies back (same wiring as Gimli in version 24).
     Fix: Gimli's level 10 axe named no targets for its area damage, so it could hurt allies.
  2. Galadriel, Elrond, Glorfindel, Haldir, Gil-galad hide among trees.
  3. Self-healing out of combat for the heroes that had none.
  4. New heroes from objects the mod already contains: Treebeard and Pippin (Wizards and Ents),
     Treebeard (Elves), the Mouth of Sauron (Evil Men).
  5. Auras: Sauron frightens, Galadriel heals allies nearby, Isildur leads.
  7. Castle walls and gates +50% health, tower arrows reach 25% farther.
  9. Flying units: a fell beast in the creature lair, an eagle in the tavern (not heroes, two at most).
 11. Skirmish computer players: medium 125%, hard 160% damage and production.

Usage: python3 -I stage31.py <v30.big> <v31.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
_, ents = big.read_index(SRC)
names = {n.lower(): n for n, o, s in ents}
cache, log = {}, []


def rd(key):
    key = key.lower()
    if key not in cache:
        cache[key] = big.read_file(SRC, names[key]).decode('latin-1')
        assert '\r\n' in cache[key] or '\n' not in cache[key], key
    return cache[key]


def wr(key, text):
    cache[key.lower()] = text


def sub(pat, new, s, n=1):
    s2, k = re.subn(pat, new, s, count=n)
    assert k == n, (pat, k)
    return s2


E = '\r\n'
OBJ = {}          # object name -> archive key
for low in names:
    if low.startswith('data\\ini\\object') and low.endswith('.ini'):
        for nm in re.findall(r'(?m)^(?:Object|ChildObject)[ \t]+(\S+)', rd(low)):
            OBJ.setdefault(nm, low)


def span(text, head_pat):
    """(start, end) of the top-level block whose first line matches head_pat; end is just before its 'End'."""
    m = re.search(r'(?m)^' + head_pat + r'[ \t]*(?:;[^\r\n]*)?\r?$', text)
    assert m, head_pat
    return m.start(), re.search(r'(?m)^End[ \t]*\r?$', text[m.start():]).start() + m.start()


def obj_edit(name, fn):
    key = OBJ[name]
    t = rd(key)
    a, b = span(t, r'(?:Object|ChildObject) ' + re.escape(name) + r'(?:[ \t]+\S+)?')
    wr(key, t[:a] + fn(t[a:b]) + t[b:])


def add_module(name, lines):
    obj_edit(name, lambda body: body + E.join(lines) + E)


def weapon(t, name):
    a = re.search(r'(?m)^Weapon ' + name + r'[ \t]*\r?$', t).start()
    return a, re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a


def inner_blocks(body, head_pat):
    """Spans of nested blocks (start of head line .. end of its End line) inside an object body."""
    out = []
    for m in re.finditer(r'(?m)^([ \t]*)' + head_pat + r'[^\r\n]*\r?\n', body):
        e = re.search(r'(?m)^' + m.group(1) + r'End[ \t]*(?:;[^\r\n]*)?\r?\n', body[m.end():])
        out.append((m.start(), m.end() + e.end()))
    return out


W = 'data\\ini\\weapon.ini'
UP = 'data\\ini\\upgrade.ini'
XP = 'data\\ini\\experiencelevels.ini'

# ================================================================ fix: Gimli's level 10 axe must not hurt allies
t = rd(W)
a, b = weapon(t, 'RohanGimliAxeLevel10')
if 'RadiusDamageAffects' not in t[a:b]:
    blk = sub(r'(?m)^(\s*MeleeWeapon\s*=\s*Yes[ \t]*)(\r?)$', lambda q: q.group(1) + q.group(2) + '\n  RadiusDamageAffects = ENEMIES NEUTRALS NOT_SIMILAR' + q.group(2), t[a:b])
    wr(W, t[:a] + blk + t[b:])
    log.append('Gimli level 10 axe: area damage limited to enemies')

# ================================================================ 1. level 10 blows
#        object           level block       weapon               radius push
BLOWS = [('GondorAragorn', 'AragornLevel10', 'GondorAragornSword', 40, 45),
         ('GondorBoromir', 'BoromirLevel10', 'BoromirSword', 35, 40),
         ('RohanEomer', 'EomerLevel10', 'EomerSword', 35, 40),
         ('GondorGandalf', 'GandalfLevel10', 'GandalfSword', 50, 55),
         ('RohanTheoden', 'TheodenLevel10', 'TheodenSword', 30, 35),
         ('RohanEowyn', 'EowynLevel10', 'EowynSword', 25, 30)]
for obj, level, wname, radius, push in BLOWS:
    upg = 'Upgrade_%sLevel10Blow' % obj
    t = rd(UP)
    assert upg not in t
    wr(UP, t.rstrip() + E + E + E.join(['Upgrade ' + upg, '  Type = OBJECT', 'End', '']))

    t = rd(XP)
    a, b = span(t, 'ExperienceLevel ' + level)
    blk = t[a:b]
    assert re.search(r'Rank\s*=\s*10\b', blk) and re.search(r'TargetNames\s*=.*\b' + obj + r'\b', blk)
    if re.search(r'(?m)^\s*Upgrades\s*=', blk):
        blk = sub(r'(?m)^(\s*Upgrades\s*=\s*[^\r\n;]*?)[ \t]*(\r?)$', r'\1 ' + upg + r'\2', blk)
    else:
        blk = sub(r'(?m)^(\s*)(Rank\s*=\s*10[ \t]*)(\r?)$', lambda q: q.group(1) + q.group(2) + q.group(3) + '\n' + q.group(1) + 'Upgrades = ' + upg + q.group(3), blk)
    wr(XP, t[:a] + blk + t[b:])

    t = rd(W)
    a, b = weapon(t, wname)
    w = t[a:b].replace('Weapon ' + wname, 'Weapon ' + wname + 'Level10', 1)
    for s0, s1 in reversed(inner_blocks(w, 'MetaImpactNugget')):
        w = w[:s0] + w[s1:]
    w = re.sub(r'(?m)^\s*RadiusDamageAffects\s*=[^\r\n]*\r?\n', '', w)
    w = sub(r'(?m)^(\s*MeleeWeapon\s*=\s*Yes[ \t]*)(\r?)$',
            lambda q: q.group(1) + q.group(2) + '\n  DamageDealtAtSelfPosition = Yes' + q.group(2) + '\n  RadiusDamageAffects = ENEMIES NEUTRALS NOT_SIMILAR' + q.group(2), w)
    w = sub(r'(?m)^(\s*Radius\s*=\s*)0\.0', r'\g<1>%d.0' % radius, w)
    w = re.sub(r'End[ \t]*\r?$', '', w).rstrip(' \t') + E.join([
        '  MetaImpactNugget', '    HeroResist = .75', '    ShockWaveAmount = %d' % push, '    ShockWaveRadius = %d' % radius, '    ShockWaveArc = 360',
        '    ShockWaveTaperOff = 1.0', '    ShockWaveSpeed = 0.0', '    ShockWaveZMult = 1.3', '  End', 'End'])
    assert len(inner_blocks(w, 'DamageNugget')) == 1
    wr(W, rd(W).rstrip() + E + E + '; --- added: %s at level 10 ---' % obj + E + w + E)

    def sets(body, wname=wname, upg=upg, obj=obj):
        assert 'PLAYER_UPGRADE' not in body, obj
        found = inner_blocks(body, r'WeaponSet[ \t]*(?:;|\r?$)')
        found = [(s0, s1) for s0, s1 in found if re.match(r'[ \t]*WeaponSet[ \t]*(?:;[^\r\n]*)?\r?\n', body[s0:s1])]
        assert found, obj
        extra, swapped = '', 0
        for s0, s1 in found:
            ws = body[s0:s1]
            cond = re.search(r'(?m)^(\s*Conditions\s*=\s*)([^\r\n;]*?)[ \t]*(;[^\r\n]*)?(\r?)$', ws)
            if cond is None:
                continue
            plain = cond.group(2).strip().upper() == 'NONE'
            new_cond = 'PLAYER_UPGRADE' if plain else cond.group(2).strip() + ' PLAYER_UPGRADE'
            ws2 = ws[:cond.start()] + cond.group(1) + new_cond + cond.group(4) + ws[cond.end():]
            if plain:
                ws2, k = re.subn(r'(Weapon\s*=\s*PRIMARY\s+)' + wname + r'\b', r'\g<1>' + wname + 'Level10', ws2)
                swapped += k
            extra += ws2
        assert swapped == 1, (obj, swapped)
        module = E.join(['  Behavior = WeaponSetUpgrade ModuleTag_Level10Blow', '    TriggeredBy = ' + upg, '  End', ''])
        end = found[-1][1]
        return body[:end] + extra + module + body[end:]
    obj_edit(obj, sets)
    log.append('level 10 blow: %s (radius %d)' % (obj, radius))

# ================================================================ 2. hiding among trees
for obj in ('ElvenGaladrielHero', 'ElvenElrond', 'ElvenGlorfindel', 'ElvenHaldir', 'ElvenGilGalad'):
    def stealth(body, obj=obj):
        assert 'StealthUpdate' not in body, obj
        forbidden = 'ATTACKING AWAY_FROM_TREES' + (' MOUNTED' if re.search(r'Conditions\s*=\s*MOUNTED', body) else '')
        return body + E.join([
            '  ; --- added: hides among trees like a ranger', '  Behavior = StealthUpdate ModuleTag_TreeStealth', '    StealthDelay = 0',
            '    StealthForbiddenConditions = ' + forbidden, '    HintDetectableConditions = IS_FIRING_WEAPON', '    FriendlyOpacityMin = 35.0%',
            '    FriendlyOpacityMax = 85.0%', '    DetectedByAnyoneRange = 120', '    PulseFrequency = 750',
            '    OrderIdleEnemiesToAttackMeUponReveal = Yes', '  End', ''])
    obj_edit(obj, stealth)
    log.append('tree stealth: ' + obj)

# ================================================================ 3. self-healing out of combat
for obj, amount in (('DeadKingHero', 15), ('MordorBalrogHero', 20), ('WyrmHero', 20), ('MordorShagrat', 10), ('MordorShelobHero', 15)):
    key = OBJ[obj]
    a, b = span(rd(key), r'(?:Object|ChildObject) ' + obj + r'(?:[ \t]+\S+)?')
    assert 'AutoHealBehavior' not in rd(key)[a:b], obj
    add_module(obj, ['  ; --- added: heals when out of combat', '  Behavior = AutoHealBehavior ModuleTag_RestHealing', '    StartsActive = Yes',
                     '    HealingAmount = %d' % amount, '    HealingDelay = 1000', '    StartHealingDelay = 30000', '    HealOnlyIfNotInCombat = Yes', '  End'])
    log.append('self-healing: ' + obj)

# ================================================================ 5. auras
add_module('MordorSauronNew', ['  ; --- added: enemies near Sauron are afraid', '  Behavior = AttributeModifierAuraUpdate ModuleTag_SauronFearAura', '    StartsActive = Yes',
                               '    BonusName = HeroRadiateFear', '    RefreshDelay = 2000', '    Range = 200', '    TargetEnemy = Yes',
                               '    ObjectFilter = ANY +INFANTRY +CAVALRY -HERO', '  End'])
add_module('ElvenGaladrielHero', ['  ; --- added: allies near Galadriel are healed', '  Behavior = AutoHealBehavior ModuleTag_GaladrielHealAura', '    StartsActive = Yes',
                                  '    HealingAmount = 15', '    HealingDelay = 2000', '    Radius = 180', '    HealOnlyOthers = Yes',
                                  '    KindOf = HERO INFANTRY CAVALRY', '  End'])
add_module('GondorIsildur', ['  ; --- added: Isildur leads the troops around him', '  Behavior = AttributeModifierAuraUpdate ModuleTag_IsildurLeadAura', '    StartsActive = Yes',
                             '    BonusName = AragornPassiveLeadership', '    RefreshDelay = 2000', '    Range = 200',
                             '    ObjectFilter = ANY +INFANTRY +CAVALRY -STRUCTURE -BASE_FOUNDATION -HERO', '  End'])
log.append('auras: Sauron fear, Galadriel healing, Isildur leadership')

# ================================================================ 4. new heroes in free keep slots (eight at most)
PT = 'data\\ini\\playertemplate.ini'
t = rd(PT)
for faction, add in (('FactionIstari', ['RohanTreeBerd', 'RohanPippin']), ('FactionElves', ['ElvesTreeBerd']), ('FactionHarad', ['MordorMouthofSauron'])):
    a, b = span(t, 'PlayerTemplate ' + faction)
    line = re.search(r'(?m)^(\s*BuildableHeroesMP\s*=\s*)([^\r\n;]*?)[ \t]*(\r?)$', t[a:b])
    heroes = line.group(2).split()
    assert all(h in OBJ for h in add) and not set(add) & set(heroes) and len(heroes) + len(add) <= 8, faction
    blk = t[a:b][:line.start()] + line.group(1) + ' '.join(heroes + add) + line.group(3) + t[a:b][line.end():]
    t = t[:a] + blk + t[b:]
    log.append('%s: + %s (now %d heroes)' % (faction, ', '.join(add), len(heroes) + len(add)))
wr(PT, t)

# ================================================================ 7. walls, gates, towers
WALLS = re.compile(r'^(GBCastle\w+|GBCampWall\w*|GBMGateDoor|GondorCastle(Gate[LR]|GateTower|Wall)|RohanCastle(Gate[LR](Tower)?|Wall)|IsengardCastle(Gate\d|Wall[AB])|GondorBaseWall|ElvenCastleWall)$')
walls = 0
for nm in sorted(OBJ):
    if WALLS.match(nm):
        def stronger(body):
            return re.sub(r'(?m)^(\s*(?:MaxHealth|InitialHealth|MaxHealthDamaged|MaxHealthReallyDamaged)\s*=\s*)(\d+(?:\.\d+)?)',
                          lambda q: q.group(1) + ('%.1f' % (float(q.group(2)) * 1.5)), body)
        before = rd(OBJ[nm])
        obj_edit(nm, stronger)
        walls += rd(OBJ[nm]) != before
t = rd(W)
towers = []
for wname in ('KeepBow', 'EvilStructureBow', 'GondorStructureBow', 'RohanStructureBow'):      # the other two use range names the mod never defines: left alone
    a, b = weapon(t, wname)
    def farther(q):
        v = q.group(2)
        return q.group(1) + (('%.1f' % (float(v) * 1.25)) if re.fullmatch(r'\d+(?:\.\d+)?', v) else '#MULTIPLY( %s 1.25 )' % v)
    blk = sub(r'(?m)^(\s*AttackRange\s*=\s*)([A-Za-z0-9_.]+)', farther, t[a:b])
    towers.append(wname + ' ' + re.search(r'AttackRange\s*=\s*([^\r\n]+)', blk).group(1).strip())
    t = t[:a] + blk + t[b:]
wr(W, t)
log.append('walls and gates strengthened: %d objects; tower range: %s' % (walls, ', '.join(towers)))

# ================================================================ 9. flying units
# The eagle: the summoned eagle's parent object has an ordinary body and no timer, so a child is enough.
key = OBJ['GondorGwaihir']
wr(key, rd(key).rstrip() + E + E + E.join([
    '; --- added: an eagle as an ordinary unit, hired in the tavern', 'ChildObject GondorEagleUnit GondorGwaihir', '  BuildCost = 2500', '  BuildTime = 45',
    '  CommandPoints = 20', '  MaxSimultaneousOfType = 2',
    '  KindOf = PRELOAD SELECTABLE CAN_CAST_REFLECTIONS SCORE NO_FREEWILL_ENTER MONSTER ARMY_SUMMARY SCARY CANNOT_RETALIATE', 'End', '']))
# The fell beast: a copy of the original riderless-in-spirit Nazgul mount, with a mortal body and no respawn.
key = OBJ['MordorFellBeast']
t = rd(key)
a, b = span(t, 'Object MordorFellBeast')
body = t[a:b].replace('Object MordorFellBeast', 'Object MordorFellBeastUnit', 1)
resp = inner_blocks(body, r'Behavior\s*=\s*RespawnUpdate\b')
assert len(resp) == 1
body = body[:resp[0][0]] + body[resp[0][1]:]
bd = inner_blocks(body, r'Body\s*=\s*RespawnBody\b')
assert len(bd) == 1
old = body[bd[0][0]:bd[0][1]]
keep = [l for l in old.split(E) if re.match(r'\s*(MaxHealth|MaxHealthDamaged|MaxHealthReallyDamaged|RecoveryTime|InitialHealth)\s*=', l)]
assert keep, old
body = body[:bd[0][0]] + E.join(['  Body = ActiveBody ModuleTag_02'] + keep + ['  End', '']) + body[bd[0][1]:]
body = sub(r'(?m)^(\s*KindOf\s*=\s*)HERO ', r'\1', body)
body = sub(r'(?m)^(\s*BuildCost\s*=\s*)\d+', r'\g<1>3000', body)
body = sub(r'(?m)^(\s*CommandPoints\s*=\s*)\d+', r'\g<1>20', body)
body = re.sub(r'(?m)^\s*(ReviveText|MaxSimultaneousOfType)\s*=[^\r\n]*\r?\n', '', body)
body = sub(r'(?m)^(\s*BuildTime\s*=[^\r\n]*)(\r?)$', lambda q: q.group(1) + q.group(2) + '\n  MaxSimultaneousOfType = 2' + q.group(2), body)
wr(key, t.rstrip() + E + E + '; --- added: a fell beast as an ordinary unit, hired in the creature lair' + E + body + 'End' + E)

CB, CS, STR = 'data\\ini\\commandbutton.ini', 'data\\ini\\commandset.ini', 'data\\lotr.str'
t = rd(CB)
for btn, obj, image, label in (('Command_ConstructFellBeastUnit', 'MordorFellBeastUnit', 'SBEvil_Plus1Nazgul', 'FellBeastUnit'),
                               ('Command_ConstructEagleUnit', 'GondorEagleUnit', 'SBGood_EagleAllies', 'EagleUnit')):
    assert btn not in t
    t = t.rstrip() + E + E + E.join(['CommandButton ' + btn, '  Command = UNIT_BUILD', '  Object = ' + obj, '  Options = CANCELABLE',
                                     '  TextLabel = CONTROLBAR:Construct' + label, '  ButtonImage = ' + image, '  ButtonBorderType = BUILD',
                                     '  DescriptLabel = CONTROLBAR:ToolTipConstruct' + label, '  Radial = Yes', '  InPalantir = Yes', '  ShowProductionCount = Yes', 'End', ''])
wr(CB, t)
t = rd(CS)
for cset, btn in (('CreatureLairCommandSet', 'Command_ConstructFellBeastUnit'), ('BreeLandTavernCommandSet', 'Command_ConstructEagleUnit'),
                  ('BreeLandTavernRank2CommandSet', 'Command_ConstructEagleUnit'), ('BreeLandTavernRank3CommandSet', 'Command_ConstructEagleUnit')):
    a, b = span(t, 'CommandSet ' + cset)
    slot = max(int(x) for x in re.findall(r'(?m)^\s*(\d+)\s*=', t[a:b])) + 1
    t = t[:b] + '  %d = %s' % (slot, btn) + E + t[b:]
wr(CS, t)
s = rd(STR)
se = '\r\n' if '\r\n' in s else '\n'
wr(STR, s.rstrip() + se + se + se.join([
    'CONTROLBAR:ConstructFellBeastUnit', '"Fell Beast"', 'END', '', 'CONTROLBAR:ToolTipConstructFellBeastUnit', '"A flying fell beast. Two at most."', 'END', '',
    'CONTROLBAR:ConstructEagleUnit', '"Great Eagle"', 'END', '', 'CONTROLBAR:ToolTipConstructEagleUnit', '"A great eagle of the Misty Mountains. Two at most."', 'END', '']) + se)
log.append('flying units: MordorFellBeastUnit (creature lair), GondorEagleUnit (tavern)')

# ================================================================ 11. skirmish computer players
AM = 'data\\ini\\attributemodifier.ini'
t = rd(AM)
for lst, pct in (('MediumAIMultiPlayer_Bonus', 125), ('HardAIMultiPlayer_Bonus', 160)):
    a, b = span(t, 'ModifierList ' + lst)
    blk = sub(r'(Modifier\s*=\s*DAMAGE_MULT\s+)\d+%', r'\g<1>%d%%' % pct, t[a:b])
    blk = sub(r'(Modifier\s*=\s*PRODUCTION\s+)[\d.]+', r'\g<1>%.2f' % (pct / 100), blk)
    t = t[:a] + blk + t[b:]
wr(AM, t)
log.append('skirmish AI: medium 125%, hard 160%')

repl = {k: v.encode('latin-1') for k, v in cache.items() if v != big.read_file(SRC, names[k]).decode('latin-1')}
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
for l in log:
    print(' -', l)
print('check', big.check(DST, len(ents)))
