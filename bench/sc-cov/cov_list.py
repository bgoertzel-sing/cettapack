#!/usr/bin/env python3
"""cov_list.py FILE.metta... -> one line per query: id kind kb pattern; then 'FILE n nested' summary on stderr"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from covlib import queries
for fn in sys.argv[1:]:
    stem = os.path.basename(fn)[:-6]; stem = stem[5:] if stem.startswith('test_') else stem
    qs, nested = queries(open(fn, errors='replace').read(), stem)
    for q in qs: print('%s\t%s\t%s\t%s' % (q[0], q[1], q[2], q[3]))
    sys.stderr.write('%s %d %d\n' % (stem, len(qs), nested))
