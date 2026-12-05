#!/usr/bin/env python3
"""sc-inc: write the 1a capture program for a (possibly edited) example without the dag: every static top-level
!(compileadd ...) becomes !(pln-cap J (collapse (compileadd ...))) (as gen_lazy.py does when no query sits in a
definition), everything else stays as written. --noq drops the query directives (compileadd-only capture).
usage: mkcap.py SRC OUT [--noq]"""
import sys, re
from edits import spans
src, outp = sys.argv[1:3]; noq = '--noq' in sys.argv
t = open(src).read(); fs = [t[a:b] for a, b in spans(t)]
assert not any((not f.startswith('!')) and '(query ' in f for f in fs), 'query in a definition: capture not used'
cap = ['(= (pln-cap $j $rs) (cap $j $rs))']; J = 0
for f in fs:
    if f.startswith('!') and '(query ' in f:
        if not noq: cap.append(f)
    elif f.startswith('!(compileadd '):
        cap.append('!(pln-cap %d (collapse %s))' % (J, f[1:])); J += 1
    else: cap.append(f)
open(outp, 'w').write('\n'.join(cap) + '\n')
print('capture', outp, 'static', J, 'noq' if noq else '')
