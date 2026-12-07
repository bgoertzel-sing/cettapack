#!/usr/bin/env python3
"""p2e test hook (order item 1, forced mismatch): make a capture well formed but wrong. Changes the first digit of the
first program output line (a line that is not a capture tag line) so that every structural check still passes (exit
status, mk_replay's tag parsing, tag heads) while the printed output no longer equals the plain program's.
usage: p2e_force_mismatch.py NAME CAPTURE_OUT  (edits in place; prints one FORCED_MISMATCH line)"""
import sys, re
name, path = sys.argv[1:3]
L = open(path, encoding='utf-8', errors='surrogateescape').read().split('\n')
for i, l in enumerate(L):
    if re.match(r'^\((cap|capq|capqc|capw|capw-end)[\s)]', l): continue
    m = re.search(r'\d', l)
    if not m: continue
    d = str((int(m.group(0)) + 1) % 10); L[i] = l[:m.start()] + d + l[m.end():]
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write('\n'.join(L))
    print('FORCED_MISMATCH %s capture line %d col %d: %s -> %s' % (name, i + 1, m.start() + 1, m.group(0), d)); break
else: print('FORCED_MISMATCH %s no program output line with a digit; capture unchanged' % name)
