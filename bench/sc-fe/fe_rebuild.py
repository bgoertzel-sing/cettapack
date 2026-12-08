#!/usr/bin/env python3
"""sc-fe Do 2: fast rebuild of a COVERED edit (fe_check said covered). No whole-file chainer run.
  common: edited program -> export_kb3 (dag, map) -> proof_proto2 -> gen_lazy (PREF.replay.tmpl)
  b1    : one cap line per static compileadd from the per-form memo; key = sha256(image id, preamble id, form text)
          (the KB is in the form text). A miss is compiled alone: preamble + that one form, one short chainer
          process, then stored. The memo is ONE append-only file, MEMO/memo.pack ("key<TAB>cap\n" lines, a later
          line wins, "-key" revokes), read once per rebuild. It used to be one file per key: 39,920 small files
          on w4, which after a long gate run had left the page cache took 300-1115 s to read back (sc-fe-followups).
  mk_replay -> PREF.replay.metta (what the kernel answers from at once; fe_verify.py checks it in the background)
usage: fe_rebuild.py PROG PREF --memo DIR [--seed BASEPROG BASECAP]  -> one JSON line
--seed fills the memo from a base program's 1a whole-file capture ((cap J ...) <-> J-th static compileadd)."""
import sys, os, json, time, subprocess, hashlib, argparse, glob
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
from edits import spans
from capdiff import IMG
from fx import runprog
ROOT = os.path.abspath(os.path.join(H, '..', '..')); SC1 = os.path.join(ROOT, 'bench', 'sc1')
# sc-fe-followups: the fast path builds its replay from static compileadd cap lines only. Main's P2C/P2D (on by
# default since PR 33) add writer-effect and closed-query capture lines (capw/capqc) that only a whole-file capture
# produces, so with them on every fast replay differed from its gate (all covered edits revoked) and the w4 first
# answer timed out at 600 s. The fast path and its gate therefore pin CETTAPACK_P2C=0 for gen_lazy and mk_replay.
# sc-fe-v3 Do 2: main's P2C/P2D stay on (as in the full path). Their capq/capqc/capw lines come only from a whole-file
# capture; fe_carry decides when the base capture's lines carry over, and every query without lines goes to the chainer.
FE_ENV = dict(os.environ)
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
def preid(pre): return sha('\n'.join(pre))
def key(iid, pre, f, pid=None): return sha('%s\0%s\0%s' % (iid, pid or preid(pre), f))   # pid: preid(pre), hoisted by callers
PACK = 'memo.pack'
def _append(memo, lines):
    """append whole lines under an exclusive lock (one write call), so concurrent rebuilds/gates never interleave"""
    import fcntl
    with open(os.path.join(memo, '.pack.lock'), 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        with open(os.path.join(memo, PACK), 'a') as f: f.write(''.join(lines)); f.flush(); os.fsync(f.fileno())
def put(memo, k, v):
    assert '\n' not in v and '\t' not in k; _append(memo, ['%s\t%s\n' % (k, v)])
def put_many(memo, kvs): _append(memo, ['%s\t%s\n' % (k, v) for k, v in kvs])
def revoke(memo, keys):
    """drop keys from the memo (fe_verify on a gate mismatch); returns how many were present"""
    m = load(memo); gone = [k for k in set(keys) if k in m]
    if gone: _append(memo, ['-%s\n' % k for k in gone])
    return len(gone)
def load(memo):
    """the whole memo as a dict (one sequential read); a torn last line (no newline) is ignored"""
    p = os.path.join(memo, PACK); m = {}
    if not os.path.exists(p): return m
    with open(p) as f: data = f.read()
    for l in data.split('\n')[:-1]:
        if l.startswith('-'): m.pop(l[1:], None)
        else:
            k, _, v = l.partition('\t'); m[k] = v
    return m
def seed(memo, iid, prog, cap):
    pre, ca = split(forms(prog)); pid = preid(pre); kvs = []
    for l in open(cap):
        if l.startswith('(cap '):
            j, rest = l[5:].split(' ', 1); kvs.append((key(iid, pre, ca[int(j)], pid), rest.rstrip('\n')[:-1]))
    put_many(memo, kvs); return len(kvs)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('pref'); ap.add_argument('--memo', required=True)
    ap.add_argument('--seed', nargs=2, default=None)
    ap.add_argument('--carry', nargs=4, default=None, metavar=('BASEPROG', 'BASEPREF', 'BASECAPOUT', 'FESIG')); a = ap.parse_args(); os.makedirs(a.memo, exist_ok=True)
    t0 = time.time(); iid = imgid(); R = dict(prog=os.path.basename(a.prog), imgid=iid[:12], imgid_ms=round((time.time() - t0) * 1000))
    if a.seed: R['seeded'] = seed(a.memo, iid, *a.seed)
    p = a.pref; t0 = time.time()
    # sc-fe-v3 Do 4: FE_CEXPORT=<t_exp binary> (bench/sc1/cpx/t_exp.c, as accept_p2d's in-process C export) exports dag/map
    # instead of export_kb3.py. FE_EXPORT_CMP=1 also runs the Python export afterwards (outside export_ms) and records
    # export_cmp = EQ / DIFF_DAG / DIFF_MAP (byte compare of both files).
    CX = os.environ.get('FE_CEXPORT'); PYX = [sys.executable, os.path.join(ROOT, 'bench/s1/kernel/export_kb3.py')]
    subprocess.run(([CX] if CX else PYX) + [a.prog, p + '.map'], stdout=open(p + '.dag', 'w'), stderr=subprocess.DEVNULL, check=True)
    R['export_ms'] = round((time.time() - t0) * 1000); R['exporter'] = 'c' if CX else 'py'
    tc = time.time()
    if CX and os.environ.get('FE_EXPORT_CMP') == '1':
        subprocess.run(PYX + [a.prog, p + '.pymap'], stdout=open(p + '.pydag', 'w'), stderr=subprocess.DEVNULL, check=True)
        e = [] if open(p + '.dag', 'rb').read() == open(p + '.pydag', 'rb').read() else ['DIFF_DAG']
        if open(p + '.map', 'rb').read() != open(p + '.pymap', 'rb').read(): e.append('DIFF_MAP')
        R['export_cmp'] = ' '.join(e) or 'EQ'; os.remove(p + '.pydag'); os.remove(p + '.pymap')
    cmp_s = time.time() - tc; t1 = time.time()   # cmp_s: the untimed compare, kept out of common_ms
    # (P2A's snap(kb, new) gives every query, test/collapse too, its own KB snapshot; the old CETTAPACK_FE_SNAP flag is gone)
    subprocess.run([sys.executable, os.path.join(ROOT, 'bench/s2/inproc/proof_proto2.py'), p + '.dag', p + '.map'], stdout=open(p + '.p2', 'w'), stderr=subprocess.DEVNULL, check=True)
    R['proofs_ms'] = round((time.time() - t1) * 1000); t1 = time.time()
    subprocess.run([sys.executable, os.path.join(SC1, 'lazy/gen_lazy.py'), a.prog, p + '.dag', p + '.map', p + '.p2', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, env=FE_ENV)
    R['gen_ms'] = round((time.time() - t1) * 1000)
    R['common_ms'] = round((time.time() - t0 - cmp_s) * 1000)
    import capdiff; w0 = capdiff.WAITED_MS[0]; t0 = time.time()
    pre, ca = split(forms(a.prog)); lines = []; miss = 0; bad = None; pid = preid(pre); memo = load(a.memo)
    for j, f in enumerate(ca):
        k = key(iid, pre, f, pid); v = memo.get(k)
        if v is None:
            miss += 1; rc, o = runprog(['(= (pln-cap $j $rs) (cap $j $rs))'] + pre + ['!(pln-cap %d (collapse %s))' % (j, f[1:])], 'fe_%d_%d' % (os.getpid(), j))
            got = [l for l in open(o) if l.startswith('(cap %d ' % j)]
            if rc != 0 or len(got) != 1: bad = 'form %d not compilable alone' % j; break
            v = got[0].rstrip('\n')[len('(cap %d ' % j):-1]; put(a.memo, k, v); memo[k] = v
        lines.append('(cap %d %s)' % (j, v))
    R['b1_ms'] = round((time.time() - t0) * 1000 - (capdiff.WAITED_MS[0] - w0)); R['memo_miss'] = miss; R['forms'] = len(ca)
    if bad: R.update(ok=False, why=bad)
    else:
        R['carry'] = False; R['carry_why'] = 'no --carry'
        if a.carry:
            import fe_carry; bp, bpref, bcap, fs = a.carry; R['carry'], R['carry_why'] = fe_carry.decide(bp, a.prog, fs, bpref, p)
            if R['carry']: cl = fe_carry.p2c_lines(bcap); lines += cl; R['carried_lines'] = len(cl)
        open(p + '.carried', 'w').write('1\n' if R['carry'] else '0\n')   # fe_verify filters the full capture the same way
        # sc-fe-v3b: an edit that reaches queries has no capq/capqc/capw lines (only a whole-file capture makes them), so
        # with P2C on every closed query became pln-qi-full-fallback, a full chainer search: w4 e3/e16-e20 answered after
        # 600+ s. For those edits only, rebuild the template with CETTAPACK_P2C=0 (the fu lazy replay: queries answer from
        # the cap lines); fe_verify then checks the fast answer against the plain chainer's answer lines with P2C on.
        ME = FE_ENV; R['p2c0'] = False
        if not R['carry'] and FE_ENV.get('CETTAPACK_P2C', '1') != '0' and os.environ.get('FE_REACH_P2C0', '1') == '1':
            t2 = time.time(); ME = dict(FE_ENV, CETTAPACK_P2C='0')
            subprocess.run([sys.executable, os.path.join(SC1, 'lazy/gen_lazy.py'), a.prog, p + '.dag', p + '.map', p + '.p2', p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, env=ME)
            R['regen_ms'] = round((time.time() - t2) * 1000); R['p2c0'] = True
        open(p + '.p2c0', 'w').write('1\n' if R['p2c0'] else '0\n')
        open(p + '.partcap', 'w').write('\n'.join(lines) + '\n')
        t1 = time.time()
        subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), p, p + '.partcap'], stdout=subprocess.DEVNULL, check=True, env=ME)
        R['mkreplay_ms'] = round((time.time() - t1) * 1000)
        R.update(ok=True, replay=p + '.replay.metta', replay_sha=sha(open(p + '.replay.metta', 'rb').read())[:16])
    print(json.dumps(R), flush=True)
if __name__ == '__main__': main()
