#!/usr/bin/env python3
"""sc-fe Do 3/4: route an edited program. Opt-in: does nothing unless CETTAPACK_FAST_EDIT=1.
  off                      -> prints 'FE off', exit 3: the caller takes its normal (1a) path, nothing is read or written.
  sha in MEMO/revoked      -> 'FE full revoked'           (a background gate disagreed on this program before)
  fe_check not covered     -> 'FE full <reason>'
  fe_rebuild failed        -> 'FE full rebuild'
  else                     -> 'FE fast <PREF>.replay.metta <check_ms> <rebuild_ms>': answer from this replay file now;
                              fe_verify.py is started detached at nice 19 (one gate at a time via its flock) and revokes
                              on any difference. The query path never waits for it.
usage: fe_route.py PROG PREF --rec BASE_RECORD --memo DIR --ledger FILE [--carry BASEPROG BASEPREF BASECAPOUT FESIG]"""
import sys, os, subprocess, argparse, time, json
H = os.path.dirname(os.path.abspath(__file__)); FC = os.environ.get('FE_CHECK', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fe_check'))
def main():
    if os.environ.get('CETTAPACK_FAST_EDIT') != '1': print('FE off'); sys.exit(3)
    ap = argparse.ArgumentParser(); ap.add_argument('prog'); ap.add_argument('pref'); ap.add_argument('--rec', required=True)
    ap.add_argument('--memo', required=True); ap.add_argument('--ledger', required=True)
    ap.add_argument('--carry', nargs=4, default=None, metavar=('BASEPROG', 'BASEPREF', 'BASECAPOUT', 'FESIG'))   # sc-fe-v3 Do 2: P2C/P2D lines (fe_carry)
    a = ap.parse_args()
    import hashlib; psha = hashlib.sha256(open(a.prog, 'rb').read()).hexdigest(); rv = os.path.join(a.memo, 'revoked')
    if os.path.exists(rv) and psha in open(rv).read().split(): print('FE full revoked'); return
    c = subprocess.run([FC, 'check', a.rec, a.prog], capture_output=True, text=True, errors='replace').stdout.split()
    kv = dict(x.split('=', 1) for x in c[2:] if '=' in x)
    if len(c) < 2 or c[1] != 'covered': print('FE full', kv.get('reason', 'check-failed')); return
    t0 = time.time(); r = subprocess.run([sys.executable, os.path.join(H, 'fe_rebuild.py'), a.prog, a.pref, '--memo', a.memo] + (['--carry'] + a.carry if a.carry else []), capture_output=True, text=True, errors='replace')
    try: j = json.loads(r.stdout.strip().split('\n')[-1])
    except ValueError: j = {}
    if not j.get('ok'): print('FE full rebuild'); return
    rb = round((time.time() - t0) * 1000)
    # the gate moves PREF.replay.metta aside while it runs; serve from a copy so the query path is never affected
    srv = a.pref + '.serve.replay.metta'; open(srv, 'wb').write(open(a.pref + '.replay.metta', 'rb').read())
    subprocess.Popen([sys.executable, os.path.join(H, 'fe_verify.py'), a.prog, a.pref, '--memo', a.memo, '--ledger', a.ledger],
                     stdout=open(a.pref + '.gate.json', 'w'), stderr=open(a.pref + '.gate.err', 'w'), start_new_session=True, preexec_fn=lambda: os.nice(19))
    print('FE fast', srv, kv.get('ms'), rb)
if __name__ == '__main__': main()
