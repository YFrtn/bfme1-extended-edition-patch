"""Version 35, applied on top of ExtendedEdition_v34.big.

  Fix for the crash at start (shagrat.ini, line 669). Versions 30 and 31 appended modules "at the end of
  the object", taking the first unindented 'End' for that end. Some files close an inner module with an
  unindented 'End', so the new module landed inside another module. Every module added that way is now
  moved to the real end of its object: the last 'End' before the next object header.

Usage: python3 -I stage35.py <v34.big> <v35.big>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import big

SRC, DST = sys.argv[1], sys.argv[2]
_, ents = big.read_index(SRC)
HEAD = re.compile(r'^(Object|ChildObject)[ \t]+\S+')
ADDED = re.compile(r'^  ; --- added: (hides among trees|heals when out of combat|enemies near Sauron|allies near Galadriel|Isildur leads)')
repl, moved, fine = {}, [], []
for name, off, size in ents:
    low = name.lower()
    if not (low.startswith('data\\ini\\object') and low.endswith('.ini')):
        continue
    text = big.read_file(SRC, name).decode('latin-1')
    if '; --- added: ' not in text:
        continue
    lines = text.split('\r\n')
    # cut out every added module, remembering which object it was written for
    out, pending, owner, i = [], [], None, 0
    while i < len(lines):
        l = lines[i]
        if HEAD.match(l):
            owner = l.split()[1]
        if ADDED.match(l):
            j = i + 1
            assert lines[j].startswith('  Behavior = '), (name, i, lines[j])
            while lines[j] != '  End':
                j += 1
            pending.append((owner, lines[i:j + 1], len(out)))
            i = j + 1
            continue
        out.append(l)
        i += 1
    if not pending:
        continue
    # the real end of an object: the last 'End' line before the next header (or the end of the file)
    heads = [k for k, l in enumerate(out) if HEAD.match(l)]
    for owner, block, was in reversed(pending):
        h = next(k for k in heads if out[k].split()[1] == owner)
        nxt = min([k for k in heads if k > h] + [len(out)])
        end = max(k for k in range(h, nxt) if re.match(r'^[ \t]*End[ \t]*(;.*)?$', out[k], re.I))
        (fine if was == end else moved).append('%s (%s): line %d -> %d' % (owner, name.split('\\')[-1], was + 1, end + 1))
        out[end:end] = block
        heads = [k if k < end else k + len(block) for k in heads]
    new = '\r\n'.join(out)
    if new != text:
        repl[low] = new.encode('latin-1')
n = big.rebuild(SRC, DST, repl)
print('written', DST, n, 'entries;', len(repl), 'files changed')
print('MOVED:')
[print('  ', x) for x in moved]
print('already in place:')
[print('  ', x) for x in fine]
print('check', big.check(DST, len(ents)))
