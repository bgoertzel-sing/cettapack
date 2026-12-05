#!/usr/bin/env python3
"""sc-inc Do 3 (partial cost, measured): the per-form cap memo's work for one edit = compile only the new or
changed compileadd form, alone after the program's preamble (non-compileadd, non-query directives). Deletes and
query adds need no chainer run (memo lines are dropped or untouched). Records wall ms and the cap line sha,
which must equal the in-context line of the full edited capture (capdiff.py new_line_sha) byte for byte.
usage: cappart.py WORKLOAD [IDS..]  -> out/cappart_WORKLOAD.jsonl"""
import sys, os, json, time
from edits import spans, H, load
from forms import X
from capdiff import caps
from fx import runprog
w = sys.argv[1]; ids = [int(a) for a in sys.argv[2:]]
t = open(X + w + '.metta').read(); fs = [t[a:b] for a, b in spans(t)]
pre = [f for f in fs if not f.startswith('!(compileadd ') and '(query ' not in f]
hd = ['(= (pln-cap $j $rs) (cap $j $rs))'] + pre
ed = json.load(open(os.path.join(H, 'edits', w + '.json')))['edits']
cd = {}
p = os.path.join(H, 'out', 'capdiff_%s_noq.jsonl' % w)
if os.path.exists(p):
    for l in open(p): r = json.loads(l); cd[r['id']] = r
out = open(os.path.join(H, 'out', 'cappart_%s.jsonl' % w), 'a')
for i in ids or range(len(ed)):
    e = ed[i]
    if e['op'] == 'none': continue
    rec = dict(workload=w, id=i, cls=e['class'], op=e['op'])
    if e['op'] in ('replace', 'insert_after') and e['new'].startswith('!(compileadd'):
        J = cd.get(i, {}).get('edit_J', 0)
        import capdiff; w0 = capdiff.WAITED_MS[0]
        t0 = time.time(); rc, o = runprog(hd + ['!(pln-cap %d (collapse %s))' % (J, e['new'][1:])], '%s_part%d' % (w, i))
        ms = (time.time() - t0) * 1000 - (capdiff.WAITED_MS[0] - w0); C, _ = caps(o)
        ref = cd.get(i, {}).get('new_line_sha')
        rec.update(rc=rc, ms=round(ms), line_sha=C.get(J), ref_sha=ref, byte_equal=(ref is not None and C.get(J) == ref))
    else: rec.update(rc=0, ms=0, note='no chainer run: delete drops the memo line, query add leaves cap lines alone')
    out.write(json.dumps(rec) + '\n'); out.flush(); print(json.dumps(rec), flush=True)
