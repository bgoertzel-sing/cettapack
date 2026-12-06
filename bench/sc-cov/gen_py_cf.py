#!/usr/bin/env python3
"""gen_py_cf.py TEST_PETTACHAINER.py OUTDIR : p2b, the py test test_conjunction_frontier_keeps_individual_derivations
(PeTTaChainer b0e24f9b tests/test_pettachainer.py) as a .metta file, like gen_py.py does for the acceptance game.
PeTTaChainer() = import petta_chainer + load logic config pln; add_atom = compileadd; handler.query(atom, steps=N)
= (query N KB atom).  Form indices: 0 import, 1 logic config, 2-6 the 5 statements, 7 'present', 8 'past'
(the design report's ids py_conjunction_frontier#7, #8).  The statements and queries are extracted from the test
source, not retyped."""
import sys, os, re
src = open(sys.argv[1]).read()
m = re.search(r'def test_conjunction_frontier_keeps_individual_derivations\(self\):(.*?)\n    def ', src, re.S)
body = m.group(1)
stmts = re.findall(r'"(\(: [^"]*\))",', body.split('handler.add_atom')[0])
qs = re.findall(r'handler\.query\(\s*"([^"]*)",\s*steps=(\d+)', body)
assert len(stmts) == 5 and len(qs) == 2, (stmts, qs)
kb = 'kbpyconjfrontier'
L = ['!(import! &self ../petta_chainer)', '!(import! &self ../logic_configs/pln)']
L += ['!(compileadd %s %s)' % (kb, s) for s in stmts]
L += ['!(query %s %s %s)' % (n, kb, q) for q, n in qs]
open(os.path.join(sys.argv[2], 'py_conjunction_frontier.metta'), 'w').write('\n'.join(L) + '\n')
print('py_conjunction_frontier', len(L))
