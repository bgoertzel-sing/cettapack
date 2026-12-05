#!/usr/bin/env python3
"""sc-fe: classify a gate mismatch. For WORKLOAD ID: the edited program with every !(test (query ..) expected) turned
into a bare !(query ..) (so the whole-file capture cannot abort), fast rebuild with a FRESH memo, then
  memo_ok   = fast replay bytes == full 1a replay bytes (the cap memo and the fast path reproduce the 1a route exactly)
  route_ok  = the 1a replay's output == the plain chainer's output (the 1a kernel route itself is faithful here)
memo_ok and not route_ok => the mismatch is a kernel-route divergence that the 1a route has too, not a fast-path error.
usage: fe_classify.py WORKLOAD ID WORKDIR  -> one JSON line"""
import sys, os, json, subprocess, shutil
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import edits
from capdiff import IMG
w, i, wd = sys.argv[1], int(sys.argv[2]), sys.argv[3]; os.makedirs(wd, exist_ok=True)
tmp = os.path.join(wd, 'c_%s_%d.metta' % (w, i)); edits.apply(w, i, tmp); t = open(tmp).read(); out = []; last = 0
for a, b in edits.spans(t):
    f = t[a:b]
    if f.startswith('!(test'):
        g = edits.sc.parse(edits.sc.tok(f.lstrip('!')))[0]; f = '!' + edits.sc.S(g[1])
    out.append(t[last:a] + f); last = b
pref = os.path.join(edits.X, 'sci_fc_%s_e%d' % (w, i)); src = pref + '.src.metta'; open(src, 'w').write(''.join(out) + t[last:])
memo = os.path.join(wd, 'memo_%s_%d' % (w, i)); shutil.rmtree(memo, ignore_errors=True)
rb = subprocess.run([sys.executable, os.path.join(H, 'fe_rebuild.py'), src, pref, '--memo', memo], capture_output=True, text=True, errors='replace')
R = dict(workload=w, id=i, rebuild_ok='"ok": true' in rb.stdout)
if R['rebuild_ok']:
    v = json.loads(subprocess.run([sys.executable, os.path.join(H, 'fe_verify.py'), src, pref, '--memo', memo, '--ledger', os.path.join(wd, 'ledger_c.tsv')], capture_output=True, text=True, errors='replace').stdout.strip().split('\n')[-1])
    R['memo_ok'] = v['agree'] if v.get('mode') == 'replay_bytes' else None; R['mode'] = v.get('mode')
    env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH=os.environ.get('FE_LD_LIBRARY_PATH', os.environ.get('LD_LIBRARY_PATH', '')))
    run = lambda p: subprocess.run(['timeout', '600', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', p], cwd=IMG, capture_output=True, env=env).stdout
    R['route_ok'] = run(pref + '.replay.metta') == run(src)
print(json.dumps(R)); open(os.path.join(wd, 'classify.jsonl'), 'a').write(json.dumps(R) + '\n')
for f in os.listdir(edits.X):
    if f.startswith('sci_fc_%s_e%d.' % (w, i)): os.remove(os.path.join(edits.X, f))
