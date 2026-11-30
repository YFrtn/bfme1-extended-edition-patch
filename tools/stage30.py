"""Version 30, applied on top of ExtendedEdition_v29.big.

  Aragorn, Legolas and Gimli hide among trees like rangers: the stealth module of Faramir
  (a hero that already does this), without his mounted condition and voice line.

Usage: python3 -I stage30.py <v29.big> <v30.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
repl = {}
for key, obj in (('data\\ini\\object\\goodfaction\\units\\gondor\\aragorn.ini', 'GondorAragorn'),
                 ('data\\ini\\object\\goodfaction\\units\\rohan\\legolas.ini', 'RohanLegolas'),
                 ('data\\ini\\object\\goodfaction\\units\\rohan\\gimli.ini', 'RohanGimli')):
    t = big.read_file(SRC, key).decode('latin-1')
    e = '\r\n' if '\r\n' in t else '\n'
    m = re.search(r'(?m)^Object ' + obj + r'[ \t]*\r?$', t)
    end = re.search(r'(?m)^End[ \t]*\r?$', t[m.start():]).start() + m.start()
    assert 'StealthUpdate' not in t[m.start():end] and 'ModuleTag_TreeStealth' not in t
    module = e.join([
        '  ; --- added: hides among trees like a ranger',
        '  Behavior = StealthUpdate ModuleTag_TreeStealth',
        '    StealthDelay = 0',
        '    StealthForbiddenConditions = ATTACKING AWAY_FROM_TREES',
        '    HintDetectableConditions = IS_FIRING_WEAPON',
        '    FriendlyOpacityMin = 35.0%',
        '    FriendlyOpacityMax = 85.0%',
        '    DetectedByAnyoneRange = 120',
        '    PulseFrequency = 750',
        '    OrderIdleEnemiesToAttackMeUponReveal = Yes',
        '  End', ''])
    repl[key] = (t[:end] + module + t[end:]).encode('latin-1')
    print(obj, 'ok')
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries; check', big.check(DST))
