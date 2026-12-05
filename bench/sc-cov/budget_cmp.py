#!/usr/bin/env python3
"""budget_cmp.py REFDIR SWEEPDIR "B1 B2 .." ID... : per query id (stem#k), the chainer answer at each swept budget vs the
full-budget reference: '=' same answer list (bit-exact TVs), '0' no answer, 'x' different. Prints one row per id."""
import sys, json, os
R, W, BS = sys.argv[1], sys.argv[2], sys.argv[3].split(); ids = sys.argv[4:]
def load(p):
    try: return json.load(open(p))
    except Exception: return None
for i in ids:
    st, k = i.split('#'); ref = load(os.path.join(R, st + '.ref.json')) or {}; full = ref.get(i)
    row = []
    for B in BS:
        pre = 'bsw%s_%s' % (B, ('test_' + st) if not st.startswith('py_') else st)
        d = load(os.path.join(W, 'b' + B, pre + '.ref.json')) or {}; a = d.get(pre + '#' + k)
        row.append('=' if a == full else ('0' if not a else 'x'))
    print('%-28s %s  full=%s' % (i, ' '.join('%s:%s' % (B, c) for B, c in zip(BS, row)), json.dumps(full)[:70]))
