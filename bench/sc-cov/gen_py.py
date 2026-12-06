#!/usr/bin/env python3
"""gen_py.py BRAG.py OUTDIR : the py tests' PeTTaChainer programs as .metta files (same atoms, same query calls).
tests/test_base_rate_acceptance_game.py at b0e24f9b calls query_pettachainer_acceptance(DEFAULT_PREDICATES, n)
three times: sample_count 10 (t2: test_pettachainer_accepts_profitable_contracts_from_goal_truth) and 10, 25
(t3: run_acceptance_game(sample_counts=(10, 25))).  PeTTaChainer() = import petta_chainer + load logic config pln;
add_atoms_no_check = compileadd per atom; query = (query 800 KB (: $prf (AcceptContract contractX) $tv)).
Form indices: 0 import, 1 logic config, 2.. atoms, then one query per predicate (s10: #80-85, s25: #170-175)."""
import sys, os, importlib.util
spec = importlib.util.spec_from_file_location('brag', sys.argv[1]); m = importlib.util.module_from_spec(spec)
sys.modules['brag'] = m; spec.loader.exec_module(m)
for name, n in (('py_acceptance_s10_t2', 10), ('py_acceptance_s10_t3', 10), ('py_acceptance_s25_t3', 25)):
    kb = 'kbpy%s' % name.split('_', 2)[2].replace('_', '')
    L = ['!(import! &self ../petta_chainer)', '!(import! &self ../logic_configs/pln)']
    L += ['!(compileadd %s %s)' % (kb, a) for a in m._acceptance_atoms(m.DEFAULT_PREDICATES, n)]
    L += ['!(query 800 %s (: $prf (AcceptContract contract%s) $tv))' % (kb, p.name) for p in m.DEFAULT_PREDICATES]
    open(os.path.join(sys.argv[2], name + '.metta'), 'w').write('\n'.join(L) + '\n')
    print(name, len(L))
