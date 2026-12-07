#!/usr/bin/env python3
"""sc-fe-followups acceptance 2: w4 b1 and first answer per covered edit, before (v2 gate_r2_w4.jsonl) and after
(this task, FE_EVICT=1 cold memo). first answer = check + fast rebuild + answer (v2's definition).
usage: fe_fu_w4table.py BEFORE.jsonl AFTER.jsonl -> markdown"""
import sys, json, statistics as st
B = {j['id']: j for j in map(json.loads, open(sys.argv[1]))}; A = {j['id']: j for j in map(json.loads, open(sys.argv[2]))}
def fa(j): return j['check_ms'] + j['rebuild_ms'] + j['answer_ms']
print('| edit | op | b1 before s | miss | b1 after s | miss | first answer before s | first answer after s | after: export / gen / mk_replay / answer s |')
print('|---|---|---|---|---|---|---|---|---|')
for i in sorted(B):
    b, a = B[i], A.get(i)
    if not a: print('| %d | %s | %.1f | %d | - | - | %.0f | - | - |' % (i, b['op'], b['b1_ms'] / 1e3, b['memo_miss'], fa(b) / 1e3)); continue
    print('| %d | %s | %.1f | %d | %.1f | %d | %.0f | %.1f | %.1f / %.1f / %.1f / %.1f |' % (i, b['op'], b['b1_ms'] / 1e3, b['memo_miss'], a['b1_ms'] / 1e3, a['memo_miss'],
          fa(b) / 1e3, fa(a) / 1e3, a['export_ms'] / 1e3, a['gen_ms'] / 1e3, a['mkreplay_ms'] / 1e3, a['answer_ms'] / 1e3))
ids = [i for i in B if i in A]
for k, f in (('b1 s', lambda j: j['b1_ms'] / 1e3), ('first answer s', lambda j: fa(j) / 1e3), ('export s', lambda j: j.get('export_ms', 0) / 1e3)):
    print('\nmedian %s: before %.1f, after %.1f (n=%d)' % (k, st.median(f(B[i]) for i in ids), st.median(f(A[i]) for i in ids), len(ids)) if k != 'export s' else
          '\nmedian export s after: %.1f; answer rc after: %s' % (st.median(f(A[i]) for i in ids), sorted(set(A[i]['answer_rc'] for i in ids))))
