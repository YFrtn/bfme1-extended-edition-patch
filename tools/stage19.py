"""Version 19, applied on top of ExtendedEdition_v18.big: rock-paper-scissors balance for the top heroes.

Every top hero has 5000 health and deals about 165 damage per second before armour.
Armour then gives each one a favoured and an unfavoured opponent:

  attacker -> defender   effective damage per second   time to kill
  Balrog    -> blades     250                            20 s      (blades = Isildur, Gil-galad)
  blades    -> Balrog     110                            45 s
  Galadriel -> Balrog     250                            20 s
  Balrog    -> Galadriel  110                            45 s
  blades    -> Galadriel  215                            23 s
  Galadriel -> blades     110                            45 s
  Sauron   <-> anyone     about even (110/110 with the Balrog, 200-215 both ways with the others)

Attack periods used (DelayBetweenShots + PreAttackDelay): Sauron 3.0 s, Galadriel 2.025 s, Isildur 1.2 s,
Gil-galad 1.1 s, Balrog 2.8 s (800 FLAME + 1000 SIEGE per swipe, halved against Sauron by the weapon itself).

Usage: python3 -I stage19.py <dir with text files extracted from v18> <v18.big> <v19.big>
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


def edit_object(p, name, fn):
    t = rd(p) if p.replace('/', '\\').lower() not in repl else repl[p.replace('/', '\\').lower()].decode('latin-1')
    m = re.search(r'(?m)^Object[ \t]+' + re.escape(name) + r'[ \t]*\r?$', t)
    assert m, name
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).end() + m.start()
    put(p, t[:m.start()] + fn(t[m.start():end]) + t[end:])


def set_armor(old_names, new):
    def fn(o):
        o2, k = re.subn(r'(?m)^(\s*Armor\s*=\s*)(?:' + '|'.join(old_names) + r')\b', r'\g<1>' + new, o)
        assert k == len(old_names), (new, k)
        return o2
    return fn


# --- armours
p = 'data/ini/armor.ini'
t = rd(p)
e = nl(t)
ARMORS = {
    'TopBladeArmor': ['DEFAULT 75%', 'PIERCE 50%', 'CRUSH 50%', 'SLASH 75%', 'URUK 75%', 'HERO 120%', 'HERO_RANGED 100%',
                      'MAGIC 67%', 'FLAME 45%', 'SIEGE 34%', 'UNDEFINED 0%'],
    'TopGaladrielArmor': ['DEFAULT 10%', 'PIERCE 10%', 'SPECIALIST 10%', 'CRUSH 15%', 'SLASH 15%', 'URUK 15%', 'HERO 130%',
                          'HERO_RANGED 25%', 'MAGIC 50%', 'FLAME 20%', 'SIEGE 15%', 'UNDEFINED 10%'],
    'TopSauronArmor': ['DEFAULT 50%', 'PIERCE 40%', 'CRUSH 50%', 'SLASH 60%', 'URUK 50%', 'HERO 130%', 'HERO_RANGED 100%',
                       'MAGIC 130%', 'FLAME 40%', 'SIEGE 30%', 'UNDEFINED 0%'],
    'TopBalrogArmor': ['DEFAULT 1%', 'SIEGE 25%', 'STRUCTURAL 25%', 'MAGIC 150%', 'HERO 67%', 'HERO_RANGED 1%', 'UNDEFINED 0%'],
}
lines = []
for name, rows in ARMORS.items():
    assert not re.search(r'(?m)^Armor ' + name + r'\b', t)
    lines += ['Armor ' + name] + ['  Armor = ' + r for r in rows] + ['End', '']
put(p, t.rstrip() + e + e + '; --- added: top hero armours (rock-paper-scissors balance) ---' + e + e.join(lines))

# --- heroes
edit_object('data/ini/object/goodfaction/units/elven/isildur.ini', 'GondorIsildur', set_armor(['HeroArmor'], 'TopBladeArmor'))
edit_object('data/ini/object/goodfaction/units/elven/gilgalad.ini', 'ElvenGilGalad', set_armor(['HeroArmor'], 'TopBladeArmor'))
edit_object('data/ini/object/goodfaction/units/elven/galadriel.ini', 'ElvenGaladrielHero', set_armor(['SauronArmor'], 'TopGaladrielArmor'))
edit_object('data/ini/object/evilfaction/sauron.ini', 'MordorSauronNew', set_armor(['NoArmor', 'SauronArmor'], 'TopSauronArmor'))


def balrog(o):
    o = set_armor(['BalrogArmor'], 'TopBalrogArmor')(o)
    return sub(r'(?m)^(\s*MaxHealth\s*=\s*)4000', r'\g<1>5000', o)


edit_object('data/ini/object/neutral/neutralunits.ini', 'MordorBalrogHero', balrog)

# --- weapons: about 165 damage per second each
p = 'data/ini/weapon.ini'
t = rd(p)


def weapon(t, name, fn):
    a = t.index('Weapon ' + name)
    assert re.match(r'Weapon ' + name + r'[ \t]*\r?\n', t[a:])
    b = re.search(r'(?m)^End[ \t]*\r?$', t[a:]).end() + a
    return t[:a] + fn(t[a:b]) + t[b:]


t = weapon(t, 'GondorIsildurSwordNew', lambda w: sub(r'(?m)^(\s*Damage\s*=\s*)300', r'\g<1>200', w))      # 200 / 1.2 s
t = weapon(t, 'ElvenGilGaladSpear', lambda w: sub(r'(?m)^(\s*Damage\s*=\s*)300', r'\g<1>185', w))         # 185 / 1.1 s
t = weapon(t, 'GaladrielSword', lambda w: sub(r'(?m)^(\s*DamageType\s*=\s*)HERO', r'\1MAGIC',
                                              sub(r'(?m)^(\s*Damage\s*=\s*)200', r'\g<1>335', w)))          # 335 / 2.025 s, magic
put(p, t)

n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed:', ', '.join(sorted(repl)))
print('check', big.check(DST, 3767))
