#!/usr/bin/env python3
"""sc-inc Do 4 prototype: per-form cap memo -> patched replay file, checked byte for byte against the 1a cold path.
For WORKLOAD and edit ID:
  common : edited example -> export_kb3 (dag, map) -> proof_proto2 -> gen_lazy (PREFIX.replay.tmpl, .capture.metta)
  full   : run PREFIX.capture.metta through the chainer (1a cold capture), mk_replay -> full replay file
  partial: cap lines from a memo keyed by sha256(KB-independent form text) built from the BASE workload's 1a capture
           (BASECAP), plus a preamble+form chainer run for each form not in the memo; mk_replay -> partial replay
  GUARD  : refuse (fall back to full) if the program configures a specializing predicate (fx_spec: context-dependent
           cap lines) or any compileadd form is not in the memo and cannot be compiled alone.
Prints one JSON line: times, memo hits/misses, byte_equal(full replay, partial replay).
usage: proto.py WORKLOAD ID BASECAP"""
import sys, os, json, time, subprocess, hashlib, shutil
from edits import spans, H, apply
from forms import X
from capdiff import IMG
from fx import runprog
ROOT = os.path.abspath(os.path.join(H, '..', '..')); SC1 = os.path.join(ROOT, 'bench', 'sc1')
T = '/hive/protomega2/work/tmp/scinc/proto'; os.makedirs(T, exist_ok=True)
w, i, basecap = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def ms(t0): return round((time.time() - t0) * 1000)
def forms(path):
    t = open(path).read(); return [t[a:b] for a, b in spans(t)]
def fsha(f): return hashlib.sha256(f.encode()).hexdigest()
# memo from the base: J-th static compileadd of the base <-> (cap J ...) line of the base capture
bf = [f for f in forms(X + w + '.metta') if f.startswith('!(compileadd ')]
memo = {}
for l in open(basecap):
    if l.startswith('(cap '):
        j, rest = l[5:].split(' ', 1); memo[fsha(bf[int(j)])] = rest.rstrip('\n')[:-1]
pref = os.path.join(X, 'sci_proto_%s_e%d' % (w, i)); src = pref + '.src.metta'; apply(w, i, src)
R = dict(workload=w, id=i, memo=len(memo))
t0 = time.time()
subprocess.run([sys.executable, os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py'), src, pref + '.map'], stdout=open(pref + '.dag', 'w'), stderr=subprocess.DEVNULL, check=True)
subprocess.run([sys.executable, os.path.join(ROOT, 'bench/s2/inproc/proof_proto2.py'), pref + '.dag', pref + '.map'], stdout=open(pref + '.p2', 'w'), stderr=subprocess.DEVNULL, check=True)
subprocess.run([sys.executable, os.path.join(SC1, 'lazy/gen_lazy.py'), src, pref + '.dag', pref + '.map', pref + '.p2', pref], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
R['common_ms'] = ms(t0)
# full (1a cold capture)
env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH='/hive/protomega2/work/toolchain/env/lib')
from capdiff import wait_load; wait_load()
t0 = time.time()
r = subprocess.run(['timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', pref + '.capture.metta'], cwd=IMG, stdout=open(pref + '.capout', 'w'), stderr=subprocess.DEVNULL, env=env)
R['full_capture_ms'] = ms(t0); R['full_rc'] = r.returncode
subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), pref, pref + '.capout'], stdout=subprocess.DEVNULL, check=True)
shutil.move(pref + '.replay.metta', pref + '.full.replay.metta')
# partial (time waiting for load1 <= 8 is excluded)
import capdiff; w0 = capdiff.WAITED_MS[0]
t0 = time.time(); fs = forms(src)
guard = [f[:50] for f in fs if 'set-specializing-predicate' in f]
pre = ['(= (pln-cap $j $rs) (cap $j $rs))'] + [f for f in fs if not f.startswith('!(compileadd ') and '(query ' not in f]
ca = [f for f in fs if f.startswith('!(compileadd ')]; lines = []; miss = 0
for j, f in enumerate(ca):
    h = fsha(f)
    if h not in memo:
        miss += 1; rc, o = runprog(pre + ['!(pln-cap %d (collapse %s))' % (j, f[1:])], 'proto_%s_%d_%d' % (w, i, j))
        got = [l for l in open(o) if l.startswith('(cap %d ' % j)]
        if rc != 0 or len(got) != 1: guard.append('form %d not compilable alone' % j); break
        memo[h] = got[0].rstrip('\n')[len('(cap %d ' % j):-1]
    lines.append('(cap %d %s)' % (j, memo[h]))
R['partial_ms'] = ms(t0) - round(capdiff.WAITED_MS[0] - w0); R['load_wait_ms'] = round(capdiff.WAITED_MS[0] - w0); R['memo_miss'] = miss; R['guard'] = guard
if guard: R['byte_equal'] = None; R['partial'] = 'REFUSED -> full rebuild'
else:
    open(pref + '.partcap', 'w').write('\n'.join(lines) + '\n')
    subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), pref, pref + '.partcap'], stdout=subprocess.DEVNULL, check=True)
    a, b = open(pref + '.full.replay.metta', 'rb').read(), open(pref + '.replay.metta', 'rb').read()
    R.update(byte_equal=a == b, replay_bytes=len(a), replay_sha=hashlib.sha256(a).hexdigest()[:16])
open(os.path.join(H, 'out', 'proto.jsonl'), 'a').write(json.dumps(R) + '\n'); print(json.dumps(R))
for f in os.listdir(X):
    if f.startswith('sci_proto_%s_e%d' % (w, i)): os.remove(os.path.join(X, f))
