#!/usr/bin/env python3
"""sc-fe Do 3: background whole-file chainer gate for a fast-rebuilt edit. Never on the query path.
Runs PREF.capture.metta through the chainer at nice 19, one gate at a time (flock on MEMO/.gate.lock),
builds the full replay and compares it byte for byte with the fast replay (PREF.replay.metta).
  agree    -> ledger line 'agree'
  mismatch -> REVOKE at once: the memo entries of every differing cap line are deleted and the program
              sha is written to MEMO/revoked (the router then takes the full path for it), a loud
              'FE-GATE MISMATCH' line goes to stderr, and the ledger mismatch counter goes up.
usage: fe_verify.py PROG PREF --memo DIR --ledger FILE [--inject J]   (--inject: corrupt fast cap line J first;
       the forced-mismatch test)"""
import sys, os, json, time, subprocess, fcntl, argparse
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.path.insert(0, os.path.join(H, '..', 'sc-inc'))
import fe_rebuild as rb
from capdiff import IMG
SC1 = rb.SC1
def caps(p): return {int(l[5:].split(' ', 1)[0]): l.rstrip('\n') for l in open(p) if l.startswith('(cap ')}
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('pref'); ap.add_argument('--memo', required=True)
    ap.add_argument('--ledger', required=True); ap.add_argument('--inject', type=int, default=None); a = ap.parse_args(); p = a.pref
    psha = rb.sha(open(a.prog, 'rb').read()); R = dict(prog=os.path.basename(a.prog), sha=psha[:16])
    if a.inject is not None:   # forced mismatch: corrupt the fast cap line and its memo entry
        pc = open(p + '.partcap').read().split('\n'); pc[a.inject] = pc[a.inject][:-1] + ' (injected))'; open(p + '.partcap', 'w').write('\n'.join(pc))
        pre, ca = rb.split(rb.forms(a.prog)); rb.put(a.memo, rb.key(rb.imgid(), pre, ca[a.inject]), pc[a.inject][len('(cap %d ' % a.inject):-1])
        subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), p, p + '.partcap'], stdout=subprocess.DEVNULL, check=True)
        R['injected'] = a.inject
    fast = open(p + '.replay.metta', 'rb').read(); os.replace(p + '.replay.metta', p + '.fast.replay.metta')
    lk = open(os.path.join(a.memo, '.gate.lock'), 'w'); t0 = time.time(); fcntl.flock(lk, fcntl.LOCK_EX); R['lock_wait_ms'] = round((time.time() - t0) * 1000)
    env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH='/hive/protomega2/work/toolchain/env/lib')
    t0 = time.time()
    r = subprocess.run(['nice', '-n', '19', 'timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', p + '.capture.metta'],
                       cwd=IMG, stdout=open(p + '.capout', 'w'), stderr=subprocess.DEVNULL, env=env)
    R['gate_ms'] = round((time.time() - t0) * 1000); R['gate_rc'] = r.returncode
    subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), p, p + '.capout'], stdout=subprocess.DEVNULL, check=True)
    full = open(p + '.replay.metta', 'rb').read(); fcntl.flock(lk, fcntl.LOCK_UN)
    R['agree'] = (r.returncode == 0 and full == fast)
    if not R['agree']:
        fc, gc = caps(p + '.partcap'), caps(p + '.capout'); diff = sorted(j for j in set(fc) | set(gc) if fc.get(j) != gc.get(j))
        pre, ca = rb.split(rb.forms(a.prog)); iid = rb.imgid(); gone = 0
        for j in diff:
            if j < len(ca):
                kp = os.path.join(a.memo, rb.key(iid, pre, ca[j]))
                if os.path.exists(kp): os.remove(kp); gone += 1
        open(os.path.join(a.memo, 'revoked'), 'a').write(psha + '\n'); R.update(diff_caps=diff[:20], n_diff=len(diff), revoked_memo=gone)
        print('FE-GATE MISMATCH %s sha=%s diff_caps=%s -> revoked, full path next' % (R['prog'], psha[:16], diff[:5]), file=sys.stderr, flush=True)
    led = open(a.ledger, 'a'); fcntl.flock(led, fcntl.LOCK_EX)
    n = sum(1 for l in open(a.ledger) if '\tmismatch\t' in l) + (0 if R['agree'] else 1)
    led.write('%s\t%s\t%s\t%d\tfe_gate_mismatch_total=%d\n' % (time.strftime('%FT%TZ', time.gmtime()), R['prog'], 'agree' if R['agree'] else 'mismatch', R['gate_ms'], n)); led.close()
    print(json.dumps(R), flush=True)
if __name__ == '__main__': main()
