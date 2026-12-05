#!/usr/bin/env python3
"""sc-inc: memo soundness check on a big workload without a full edited capture. Compiles N seeded-random
UNEDITED compileadd forms of the base, each alone after the preamble (one chainer process per form, as the memo
would), and compares each cap line byte for byte (sha of the text after '(cap J ') with the base's 1a in-context
capture (BASECAP). J = index of the form among the base's static compileadds.
usage: memochk.py WORKLOAD BASECAP N [SEED]  -> out/memochk_WORKLOAD.jsonl"""
import sys, os, json, time, random
from edits import spans, H
from forms import X
from capdiff import caps
from fx import runprog
w, basecap, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1205
t = open(X + w + '.metta').read(); fs = [t[a:b] for a, b in spans(t)]
pre = [f for f in fs if not f.startswith('!(compileadd ') and '(query ' not in f]
hd = ['(= (pln-cap $j $rs) (cap $j $rs))'] + pre
ca = [f for f in fs if f.startswith('!(compileadd ')]
B, _ = caps(basecap)
assert len(B) == len(ca), 'base capture has %d cap lines, file has %d compileadds' % (len(B), len(ca))
out = open(os.path.join(H, 'out', 'memochk_%s.jsonl' % w), 'w')
ok = 0
for J in sorted(random.Random(seed).sample(range(len(ca)), n)):
    import capdiff; w0 = capdiff.WAITED_MS[0]
    t0 = time.time(); rc, o = runprog(hd + ['!(pln-cap %d (collapse %s))' % (J, ca[J][1:])], '%s_mc%d' % (w, J))
    C, _ = caps(o); eq = C.get(J) == B[J]; ok += eq
    out.write(json.dumps(dict(workload=w, J=J, rc=rc, ms=round((time.time() - t0) * 1000 - (capdiff.WAITED_MS[0] - w0)), alone=C.get(J), in_context=B[J], byte_equal=eq)) + '\n'); out.flush()
print(w, 'memochk', ok, '/', n, 'byte-equal, seed', seed)
