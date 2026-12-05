#!/usr/bin/env python3
"""sc-inc: context-independence test for cap lines. Builds the noq capture program of WORKLOAD with the static
compileadds permuted (--shuffle SEED) or a seeded random half kept (--half SEED), each still tagged with its
ORIGINAL J; non-compileadd directives (import!, set-base-rate, ...) keep their place in front. Runs it and
compares every cap line with the base noq capture (capdiff.py --noq base). If cap J is a function of form J
alone (plus the preamble), every line matches.
usage: iso.py WORKLOAD --shuffle|--half SEED   -> out/iso_WORKLOAD.jsonl"""
import sys, os, json, random, subprocess, time, hashlib, re
from edits import spans, H
from forms import X
from capdiff import IMG, T, caps
w, mode, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = open(X + w + '.metta').read(); fs = [t[a:b] for a, b in spans(t)]
pre = []; ca = []; mixed = []
for f in fs:
    if f.startswith('!') and '(query ' in f: continue
    if f.startswith('!(compileadd '): ca.append((len(ca), f))
    else:
        if ca: mixed.append(f[:60])   # a directive after the first compileadd: moved in front (recorded)
        pre.append(f)
rng = random.Random(seed)
if mode == '--shuffle': rng.shuffle(ca)
else: ca = sorted(rng.sample(ca, max(1, len(ca) // 2)))
prog = ['(= (pln-cap $j $rs) (cap $j $rs))'] + pre + ['!(pln-cap %d (collapse %s))' % (j, f[1:]) for j, f in ca]
cm = os.path.join(X, 'sci_iso_%s.cap.metta' % w); open(cm, 'w').write('\n'.join(prog) + '\n')
env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH='/hive/protomega2/work/toolchain/env/lib')
from capdiff import wait_load; wait_load()
o = os.path.join(T, '%s.iso%s%d.out' % (w, mode[2:], seed)); t0 = time.time()
r = subprocess.run(['timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', cm],
                   cwd=IMG, stdout=open(o, 'w'), stderr=subprocess.DEVNULL, env=env)
ms = (time.time() - t0) * 1000; os.remove(cm)
bC, _ = caps(os.path.join(T, w + '.base_noq.out')); iC, _ = caps(o)
diff = [j for j in iC if iC[j] != bC.get(j)]
rec = dict(workload=w, mode=mode[2:], seed=seed, rc=r.returncode, ms=round(ms), n=len(ca), got=len(iC), mismatched=len(diff), first=diff[:10], moved_directives=mixed)
open(os.path.join(H, 'out', 'iso_%s.jsonl' % w), 'a').write(json.dumps(rec) + '\n'); print(json.dumps(rec))
