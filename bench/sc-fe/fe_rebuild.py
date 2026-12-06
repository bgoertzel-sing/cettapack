#!/usr/bin/env python3
"""sc-fe Do 2: fast rebuild of a COVERED edit (fe_check said covered). No whole-file chainer run.
  common: edited program -> export_kb3 (dag, map) -> proof_proto2 -> gen_lazy (PREF.replay.tmpl)
  b1    : one cap line per static compileadd from the per-form memo (MEMO/<key>, atomic rename);
          key = sha256(image id, preamble id, form text) (the KB is in the form text). A miss is compiled
          alone: preamble + that one form, one short chainer process, then stored.
  mk_replay -> PREF.replay.metta (what the kernel answers from at once; fe_verify.py checks it in the background)
usage: fe_rebuild.py PROG PREF --memo DIR [--seed BASEPROG BASECAP]  -> one JSON line
--seed fills the memo from a base program's 1a whole-file capture ((cap J ...) <-> J-th static compileadd)."""
import sys, os, json, time, subprocess, hashlib, argparse, glob
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
from edits import spans
from capdiff import IMG
from fx import runprog
ROOT = os.path.abspath(os.path.join(H, '..', '..')); SC1 = os.path.join(ROOT, 'bench', 'sc1')
def sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
def forms(p): t = open(p).read(); return [t[a:b] for a, b in spans(t)]
def split(fs):
    pre = [f for f in fs if not f.startswith('!(compileadd ') and '(query ' not in f]
    return pre, [f for f in fs if f.startswith('!(compileadd ')]
def imgid():
    """chainer image id: cetta stat tuple + sha of the image's top-level .metta/.pl (compile.metta, chainer) and lib/**/*.metta"""
    st = os.stat(os.path.join(IMG, 'cetta')); h = hashlib.sha256(b'%d %d' % (st.st_size, st.st_mtime_ns))
    fs = glob.glob(os.path.join(IMG, '*.metta')) + glob.glob(os.path.join(IMG, '*.pl')) + glob.glob(os.path.join(IMG, 'lib', '**', '*.metta'), recursive=True)
    for p in sorted(fs): h.update(p.encode() + b'\0' + open(p, 'rb').read())
    return h.hexdigest()
def key(iid, pre, f): return sha('%s\0%s\0%s' % (iid, sha('\n'.join(pre)), f))
def put(memo, k, v):
    tmp = os.path.join(memo, '.%s.%d' % (k, os.getpid())); open(tmp, 'w').write(v); os.replace(tmp, os.path.join(memo, k))
def seed(memo, iid, prog, cap):
    pre, ca = split(forms(prog)); n = 0
    for l in open(cap):
        if l.startswith('(cap '):
            j, rest = l[5:].split(' ', 1); put(memo, key(iid, pre, ca[int(j)]), rest.rstrip('\n')[:-1]); n += 1
    return n
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('pref'); ap.add_argument('--memo', required=True)
    ap.add_argument('--seed', nargs=2, default=None); a = ap.parse_args(); os.makedirs(a.memo, exist_ok=True)
    t0 = time.time(); iid = imgid(); R = dict(prog=os.path.basename(a.prog), imgid=iid[:12], imgid_ms=round((time.time() - t0) * 1000))
    if a.seed: R['seeded'] = seed(a.memo, iid, *a.seed)
    p = a.pref; t0 = time.time()
    subprocess.run([sys.executable, os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py'), a.prog, p + '.map'], stdout=open(p + '.dag', 'w'), stderr=subprocess.DEVNULL, check=True)
    # (P2A's snap(kb, new) gives every query, test/collapse too, its own KB snapshot; the old CETTAPACK_FE_SNAP flag is gone)
    subprocess.run([sys.executable, os.path.join(ROOT, 'bench/s2/inproc/proof_proto2.py'), p + '.dag', p + '.map'], stdout=open(p + '.p2', 'w'), stderr=subprocess.DEVNULL, check=True)
    subprocess.run([sys.executable, os.path.join(SC1, 'lazy/gen_lazy.py'), a.prog, p + '.dag', p + '.map', p + '.p2', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    R['common_ms'] = round((time.time() - t0) * 1000)
    import capdiff; w0 = capdiff.WAITED_MS[0]; t0 = time.time()
    pre, ca = split(forms(a.prog)); lines = []; miss = 0; bad = None
    for j, f in enumerate(ca):
        k = key(iid, pre, f); kp = os.path.join(a.memo, k)
        if not os.path.exists(kp):
            miss += 1; rc, o = runprog(['(= (pln-cap $j $rs) (cap $j $rs))'] + pre + ['!(pln-cap %d (collapse %s))' % (j, f[1:])], 'fe_%d_%d' % (os.getpid(), j))
            got = [l for l in open(o) if l.startswith('(cap %d ' % j)]
            if rc != 0 or len(got) != 1: bad = 'form %d not compilable alone' % j; break
            put(a.memo, k, got[0].rstrip('\n')[len('(cap %d ' % j):-1])
        lines.append('(cap %d %s)' % (j, open(kp).read()))
    R['b1_ms'] = round((time.time() - t0) * 1000 - (capdiff.WAITED_MS[0] - w0)); R['memo_miss'] = miss; R['forms'] = len(ca)
    if bad: R.update(ok=False, why=bad)
    else:
        open(p + '.partcap', 'w').write('\n'.join(lines) + '\n')
        subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), p, p + '.partcap'], stdout=subprocess.DEVNULL, check=True)
        R.update(ok=True, replay=p + '.replay.metta', replay_sha=sha(open(p + '.replay.metta', 'rb').read())[:16])
    print(json.dumps(R), flush=True)
if __name__ == '__main__': main()
