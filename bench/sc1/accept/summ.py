#!/usr/bin/env python3
"""Summarize accept.sh output: warm table, router decision (whole-file gate), cost ledger.
usage: summ.py OUTDIR   (reads OUTDIR/log.txt and OUTDIR/o/*.gen.log)
Router rule (acceptance 7): a file is routed-exact iff the replayed routed file printed every line exactly as the
chainer-only run, with the same rc, in every round (and the expanded capture equals plain), AND (cost rule) the
round-1 replay plus signature check was faster than the cold capture run. Otherwise the router
runs the chainer-only program, so its warm time is the plain time plus the signature check.
Ledger (ms): Cs = in-process C export (cexport run - empty run, floor 0) + proofs + wrapper gen + replay build;
Vs = the capture run (cold chainer-equivalent run that is also the gate reference); Di = kernel load per run
(load arm - skel arm); Tij = per-query answer time ((replay - load) / queries); B = chainer median; E = warm
median incl. signature check; K = (Cs+Vs)/(B-E) runs to break even (routed files only)."""
import sys, re, os, statistics as st
D = sys.argv[1]; L = []
for d in D.split(','): L += open(os.path.join(d, 'log.txt')).read().split('\n')
D = D.split(',')[0]
# optional: C signature check timings (csig.sh log) replace the python sigcache check in the router column
CS = {}
if len(sys.argv) > 2:
    for l in open(sys.argv[2]):
        m = re.match(r'^CSIG (\S+) warm\d=HIT wall_ms=(\d+)', l)
        if m: CS.setdefault(m.group(1), []).append(int(m.group(2)))
cold = {}; runs = {}; gate = {}; order = []; sst = {}; KU = {}
for l in L:
    if l.startswith('COLD '):
        t = l.split(); n = t[1]; cold[n] = dict(x.split('=', 1) for x in t[2:])
        if n in order: order.remove(n)
        order.append(n); gate.pop(n, None)
        for k in [k for k in runs if k[0] == n]: del runs[k]
    elif l.startswith('GATE '):
        t = l.split(); gate.setdefault(t[1], []).append((t[3].split('=')[1], t[4].split('=')[1]))
    else:
        m = re.match(r'^(\S+) (\w+) r(\d+) rc=(\d+) ms=(\d+) sig_ms=(\d+)', l)
        if m: runs.setdefault((m.group(1), m.group(2)), []).append((int(m.group(4)), int(m.group(5)), int(m.group(6))))
        m2 = re.match(r'^(\S+) replay r\d+ .* sigst=(\S+)', l)
        mk = re.match(r'^(\S+) replay r\d+ .* sigst=KEEP keep_us=(\d+)', l)
        if mk: KU.setdefault(mk.group(1), []).append(int(mk.group(2)))
        if m2: sst.setdefault(m2.group(1), []).append(m2.group(2))
def med(n, a, add_sig=False):
    v = runs.get((n, a), []); return st.median([ms + (sg if add_sig else 0) for rc, ms, sg in v]) if v else None
def kept(n):
    # review 1: proof facts left after the deny list (gen_lazy 'kept N'); 0 = every query falls back to the chainer
    try: return int(re.search(r'kept (\d+)', open(os.path.join(D, 'o', n + '.gen.log')).read()).group(1))
    except Exception: return -1
def nq(n):
    try: return int(re.search(r'queries (\d+)', open(os.path.join(D, 'o', n + '.gen.log')).read()).group(1))
    except Exception: return 0
rows = []; SB = SR = SK = 0.0
print('| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |')
print('|---|---|---|---|---|---|---|---|---|')
for n in order:
    B = med(n, 'plain'); E = med(n, 'replay', True); g = gate.get(n, [])
    ok = bool(g) and all(a == 'PASS' and c in ('EQ', '-') for a, c in g)
    sig = st.median([sg for rc, ms, sg in runs.get((n, 'replay'), [])] or [0])
    if n in CS: sig = st.median(CS[n]); E = med(n, 'replay') + sig
    # cost rule (cold ledger only, no warm medians): route iff the round-1 replay plus signature check beat the cold
    # capture run (the chainer-equivalent run the router made anyway). A gate PASS that is slower stays on the chainer.
    r1 = runs.get((n, 'replay'), [])
    vs = int(cold.get(n, {}).get('capture_ms', 0) or 0)
    cost_ok = bool(r1) and vs > 0 and r1[0][1] + sig < vs
    # review 1: the full-key C check (t_cc, sigst) must HIT with a valid replay sha in every round, and the file must
    # have a native answer at all (queries > 0 and proof facts kept > 0); else the routed run is the chainer's own.
    key_ok = (n not in sst) or all(x in ('HIT', 'KEEP') for x in sst[n])
    # v3.2 fix (a): rounds after a round-1 keep decision take the builtin keep-marker pre-check (sigst=KEEP), not t_cc.
    # cost = keep_us (1000 builtin checks in one timer pair, per check in us), not sig_ms (timer spawn overhead)
    kept_sig = [u / 1000.0 for u in KU.get(n, [])]
    keep = bool(kept_sig) or any(x == 'KEEP' for x in sst.get(n, []))
    if keep and not kept_sig: kept_sig = [sg for (rc, ms, sg), x in zip(runs.get((n, 'replay'), []), sst.get(n, [])) if x == 'KEEP']
    native = nq(n) > 0 and kept(n) != 0
    gate_ok = ok and key_ok; ok = gate_ok and cost_ok and native and not keep
    why = 'yes' if ok else ('no (no native answer)' if gate_ok and cost_ok else ('no (cost)' if gate_ok else ('no (key)' if not key_ok else 'no')))
    R = E if ok else B + (st.median(kept_sig) if keep else sig)
    SB += B; SK += E; SR += R
    rcs = '%s/%s' % (','.join(str(x[0]) for x in runs.get((n, 'plain'), [])), ','.join(str(x[0]) for x in runs.get((n, 'replay'), [])))
    kx = '%.2f' % (B / E) if all(x[0] == 0 for x in runs.get((n, 'replay'), [])) else 'n/a (replay rc!=0)'
    print('| %s | %.0f | %.0f | %s | %s | %s | %.0f | %.2f | %s |' % (n, B, E, kx, ' '.join(a for a, c in g), why, R, B / R, rcs))
    rows.append((n, B, E, ok))
print('\nSignature check in the router column: %s' % ('C t_cc HIT wall median (csig.sh)' if CS else 'per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)'))
print('Sum of medians: chainer %.0f ms, router %.0f ms -> %.2fx' % (SB, SR, SB / SR))
print('\n| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |')
print('|---|---|---|---|---|---|---|---|---|')
for n, B, E, ok in rows:
    c = cold[n]; cexp = max(0, int(c['cexport_run_ms']) - int(c['empty_run_ms']))
    Cs = cexp + int(c['proofs_ms']) + int(c['gen_ms']) + int(c['mkreplay_ms']); Vs = int(c['capture_ms'])
    sk, ld, rp = med(n, 'skel'), med(n, 'load'), med(n, 'replay'); q = nq(n)
    Di = (ld - sk) if sk is not None and ld is not None else float('nan')
    Tij = ((rp - ld) / q) if ld is not None and q else float('nan')
    K = (Cs + Vs) / (B - E) if ok and B > E else float('nan')
    print('| %s | %d | %d | %.0f | %.1f | %d | %.0f | %.0f | %s |' % (n, Cs, Vs, Di, Tij, q, B, E, '%.2f' % K if K == K else ('n/a (not routed)' if not ok else 'n/a')))
print('\nCold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:')
for n in order: c = cold[n]; print('  %s export_py=%s cexport_run=%s empty=%s sig_hit=%s (inner %s)' % (n, c['export_py_ms'], c['cexport_run_ms'], c['empty_run_ms'], c['sig_hit_ms'], c['sig_hit_inner_ms']))
