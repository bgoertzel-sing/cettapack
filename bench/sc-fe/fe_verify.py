#!/usr/bin/env python3
"""sc-fe Do 3: background whole-file chainer gate for a fast-rebuilt edit. Never on the query path.
Runs PREF.capture.metta through the chainer at nice 19, one gate at a time (flock on MEMO/.gate.lock),
builds the full replay and compares it byte for byte with the fast replay (PREF.replay.metta).
  agree    -> ledger line 'agree'. If the capture aborts (rc != 0, no cap lines) the gate compares the plain
              program's chainer output with the fast replay's output instead (mode answer_lines).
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
        # r2: the fast replay prints one extra atom too, so the forced mismatch shows in both gate modes (whole-replay
        # compare, and answer-lines compare when the edited program's own test aborts the capture)
        rp = open(p + '.replay.metta').read(); open(p + '.replay.metta', 'w').write('!(test (quote fe-injected-mismatch) (quote fe-not-injected))\n' + rp)   # prepended failing test: the edited program's own aborting test cannot hide it (a bare !(quote) prints nothing when a later test aborts)
        R['injected'] = a.inject
    fast = open(p + '.replay.metta', 'rb').read(); os.replace(p + '.replay.metta', p + '.fast.replay.metta')
    lk = open(os.path.join(a.memo, '.gate.lock'), 'w'); t0 = time.time(); fcntl.flock(lk, fcntl.LOCK_EX); R['lock_wait_ms'] = round((time.time() - t0) * 1000)
    env = dict(os.environ, CETTA_PETTA_SEARCH_MACHINE='1', LD_LIBRARY_PATH=os.environ.get('FE_LD_LIBRARY_PATH', os.environ.get('LD_LIBRARY_PATH', '')))
    t0 = time.time()
    r = subprocess.run(['nice', '-n', '19', 'timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', p + '.capture.metta'],
                       cwd=IMG, stdout=open(p + '.capout', 'w'), stderr=subprocess.DEVNULL, env=env)
    R['gate_ms'] = round((time.time() - t0) * 1000); R['gate_rc'] = r.returncode
    # sc-fe-v3 Do 2: P2C/P2D on, as in fe_rebuild. Keep the full capture's capq/capqc/capw lines only where the fast path
    # carried the base's (PREF.carried = 1); otherwise drop them, so both replays send every query to the chainer and the
    # byte compare checks the cap lines. Dropped lines are counted (queries the full path could have served natively).
    import fe_carry; cin = p + '.capout'; car = open(p + '.carried').read().strip() == '1' if os.path.exists(p + '.carried') else False
    if not car:
        ls = open(cin).readlines(); keep = [l for l in ls if not l.startswith(fe_carry.P2C_TAGS)]; R['p2c_dropped'] = len(ls) - len(keep)
        cin = p + '.capout.nop2c'; open(cin, 'w').write(''.join(keep))
    R['carried'] = car
    # sc-fe-v3b: fe_rebuild built a reach edit's template with CETTAPACK_P2C=0 (PREF.p2c0 = 1); build the full replay the same way
    p2c0 = os.path.exists(p + '.p2c0') and open(p + '.p2c0').read().strip() == '1'; R['p2c0'] = p2c0
    mk = subprocess.run([sys.executable, os.path.join(SC1, 'lazy/mk_replay.py'), p, cin], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        env=dict(rb.FE_ENV, CETTAPACK_P2C='0') if p2c0 else rb.FE_ENV)
    if r.returncode == 0 and mk.returncode == 0:
        R['mode'] = 'replay_bytes'; R['agree'] = open(p + '.replay.metta', 'rb').read() == fast
        if (p2c0 or car) and R['agree'] and os.environ.get('FE_ANS_CHECK', '1') == '1':   # v3b r2: carried edits too
            # order acceptance 2: the fast answer must equal the plain chainer's answer lines with P2C/P2D on (the
            # replay compare above only shows the P2C=0 replay matches the P2C=0 capture)
            t1 = time.time()
            pl = subprocess.run(['nice', '-n', '19', 'timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', a.prog],
                                cwd=IMG, capture_output=True, env=env)
            R['plain_ms'] = round((time.time() - t1) * 1000); t1 = time.time()
            fa = subprocess.run(['timeout', '600', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', p + '.replay.metta'],
                                cwd=IMG, capture_output=True, env=env)
            R['fastans_ms'] = round((time.time() - t1) * 1000); R['plain_rc'] = pl.returncode; R['fast_rc'] = fa.returncode
            R['ans_agree'] = pl.returncode == fa.returncode and pl.stdout == fa.stdout and len(pl.stdout) > 0
            R['ans_lines'] = pl.stdout.count(b'\n'); R['agree'] = R['ans_agree']
            if not R['ans_agree']: open(p + '.plainans', 'wb').write(pl.stdout); open(p + '.fastans2', 'wb').write(fa.stdout)
    else:
        # the whole-file capture aborted (rc != 0: e.g. the program's own !(test ...) fails after a TV edit, and the
        # chainer then prints no cap lines), so there is no full replay to compare. Fall back to the router rule:
        # the plain edited program, run by the chainer, must print exactly what the fast replay prints.
        R['mode'] = 'answer_lines'; t1 = time.time()
        pl = subprocess.run(['nice', '-n', '19', 'timeout', '2400', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', a.prog],
                            cwd=IMG, capture_output=True, env=env)
        os.replace(p + '.fast.replay.metta', p + '.replay.metta')
        fa = subprocess.run(['timeout', '600', './cetta', '--lang', 'petta', '--profile', 'extended', '--space-engine', 'native', p + '.replay.metta'],
                            cwd=IMG, capture_output=True, env=env)
        os.replace(p + '.replay.metta', p + '.fast.replay.metta')
        R['plain_ms'] = round((time.time() - t1) * 1000); R['plain_rc'] = pl.returncode; R['fast_rc'] = fa.returncode
        R['agree'] = pl.returncode == fa.returncode and pl.stdout == fa.stdout and len(pl.stdout) > 0
    fcntl.flock(lk, fcntl.LOCK_UN)
    if not R['agree']:
        fc, gc = caps(p + '.partcap'), caps(p + '.capout')
        diff = sorted(j for j in set(fc) | set(gc) if fc.get(j) != gc.get(j)) if gc else sorted(fc)   # no gate caps: revoke every entry used
        pre, ca = rb.split(rb.forms(a.prog)); iid = rb.imgid(); pid = rb.preid(pre)
        gone = rb.revoke(a.memo, [rb.key(iid, pre, ca[j], pid) for j in diff if j < len(ca)])   # memo.pack: '-key' lines
        for x in (p + '.serve.replay.metta', p + '.replay.metta'):   # review-1 F6: the served copy goes too
            if os.path.exists(x): os.remove(x)
        open(os.path.join(a.memo, 'revoked'), 'a').write(psha + '\n'); R.update(diff_caps=diff[:20], n_diff=len(diff), revoked_memo=gone)
        print('FE-GATE MISMATCH %s sha=%s diff_caps=%s -> revoked, full path next' % (R['prog'], psha[:16], diff[:5]), file=sys.stderr, flush=True)
    led = open(a.ledger, 'a'); fcntl.flock(led, fcntl.LOCK_EX)
    # review-1 F6: one line in the 1a cost ledger format (accept.sh OUT/log.txt: 'TAG name key=value ...')
    n = sum(1 for l in open(a.ledger) if l.startswith('FE-GATE ') and ' MISMATCH ' in l) + (0 if R['agree'] else 1)
    led.write('FE-GATE %s %s gate_ms=%d at=%s fe_mismatch_total=%d\n' % (os.path.basename(R['prog']), 'agree' if R['agree'] else 'MISMATCH', R['gate_ms'], time.strftime('%FT%TZ', time.gmtime()), n)); led.close()
    print(json.dumps(R), flush=True)
if __name__ == '__main__': main()
