#!/usr/bin/env python3
"""sc-inc: stale-answer canary for the per-form cap memo. For a program, compare each static compileadd's cap line
in context (noq capture, in order) with the same form compiled alone (preamble + that one form). A mismatch means
the cap line depends on earlier forms: a per-form memo would serve a stale line, so the guard must refuse it.
usage: fx.py PROGRAM.metta  -> one JSON line: per J in-context sha, isolated sha, equal?"""
import sys, os, json, subprocess, hashlib, re, shutil
from edits import spans, H
from forms import X
from capdiff import IMG, T, caps
def runprog(lines, tag):
    from capdiff import wait_load; wait_load()
    cm = os.path.join(X, 'sci_fx_%s.cap.metta' % tag); open(cm, 'w').write('\n'.join(lines) + '\n')
    env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH='/hive/protomega2/work/toolchain/env/lib')
    o = os.path.join(T, 'fx_%s.out' % tag)
    r = subprocess.run(['timeout', '600', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', cm],
                       cwd=IMG, stdout=open(o, 'w'), stderr=subprocess.DEVNULL, env=env)
    os.remove(cm); return r.returncode, o
if __name__ == '__main__':
    p = sys.argv[1]; name = os.path.basename(p).replace('.metta', '')
    t = open(p).read(); fs = [t[a:b] for a, b in spans(t)]
    pre = [f for f in fs if not f.startswith('!(compileadd ') and '(query ' not in f]
    ca = [f for f in fs if f.startswith('!(compileadd ')]
    hd = ['(= (pln-cap $j $rs) (cap $j $rs))'] + pre
    rc, o = runprog(hd + ['!(pln-cap %d (collapse %s))' % (j, f[1:]) for j, f in enumerate(ca)], name + '_ctx'); C, _ = caps(o)
    res = []
    for j, f in enumerate(ca):
        rc2, o2 = runprog(hd + ['!(pln-cap %d (collapse %s))' % (j, f[1:])], '%s_iso%d' % (name, j)); I, _ = caps(o2)
        res.append(dict(J=j, ctx=C.get(j), iso=I.get(j), equal=C.get(j) == I.get(j)))
    rec = dict(program=name, rc=rc, n=len(ca), mismatched=[r['J'] for r in res if not r['equal']], rows=res)
    open(os.path.join(H, 'out', 'fx.jsonl'), 'a').write(json.dumps(rec) + '\n'); print(json.dumps(rec))
