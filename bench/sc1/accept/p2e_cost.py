#!/usr/bin/env python3
"""p2e cost gate (t-2026-12-07-cettapack-sc-p2e-verify-cost, order item 2): route-or-keep from several paired samples,
with hysteresis, and a no-regression exit.

A sample is one pair run back to back under the same load: the chainer (plain program) time P and the routed time
R = replay run + key check. Its ratio is x = P / R (> 1: the router is faster).
State file (JSON, one per program version, kept in the cache next to the key entry): samples, state, history.

  p2e_cost.py STATE add P_MS R_MS KEY_MS [SRC]   append a sample
  p2e_cost.py STATE decide                       print and store the decision

Hysteresis: a file enters the router only when it is clearly faster by more than one sample's noise, and leaves it as soon
as its median falls under break-even. Entering and leaving use different bars:
  enter (probation -> route):  m - 2 se >= 1 + H   (confidence bound above the band)
  leave (route -> keep):       m < 1.00            (the no-regression rule; the break-even point itself)
H (P2E_COST_H, default 0.05) is the noise of one paired sample, measured: the median robust CV (1.4826 MAD / median)
of the paired ratios over all files of two full repeats was 0.047 (evidence/p2e-2026-12-07/e2e/noise.txt). Rule v1
(enter on m - 2 se >= 1.00, no band) let explicit_exists and forward_backward_compose (true ratio 1.02 to 1.04) route in
one repeat and not in the other; v1's runs are kept as evidence.
  m  = median of the ratios, n = number of samples
  se = 1.2533 * s / sqrt(n) (standard error of a median), s = max(1.4826 * MAD, sample stdev, 0.01 * m): the larger of
       the robust and the plain spread, because with 3 samples the MAD alone can be near 0
  state 'probation' (a new program version)
    n < NMIN               -> MORE
    m - 2 se >= 1 + H      -> ROUTE  (clearly faster than the band; 2 se shrinks as samples are added)
    m + 2 se <  1 + H      -> KEEP   (clearly not above the band)
    n < NMAX               -> MORE   (undecided: take another sample)
    else                   -> KEEP   (still undecided at NMAX: stay on the chainer)
  state 'route'            -> KEEP if m < 1.00 (no-regression rule: the routed median fell below 1.00x of the
                              chainer), else ROUTE. A routed file is not re-tested against m - 2 se.
  state 'keep'             -> KEEP until the program's next version (a new key, a new state file)
env: P2E_COST_NMIN (3), P2E_COST_NMAX (9), P2E_COST_H (0.05).
"""
import sys, json, os, statistics as st, math
H = float(os.environ.get('P2E_COST_H', '0.05')); NMIN = int(os.environ.get('P2E_COST_NMIN', '3')); NMAX = int(os.environ.get('P2E_COST_NMAX', '9'))
path, cmd = sys.argv[1], sys.argv[2]
S = json.load(open(path)) if os.path.exists(path) else {'samples': [], 'state': 'probation', 'history': []}
def save():
    tmp = path + '.tmp'; json.dump(S, open(tmp, 'w')); os.replace(tmp, path)
if cmd == 'add':
    p, r, k = (float(v) for v in sys.argv[3:6]); src = sys.argv[6] if len(sys.argv) > 6 else '-'
    S['samples'].append({'plain': p, 'routed': r + k, 'replay': r, 'key': k, 'ratio': p / max(r + k, 1.0), 'src': src})
    save(); sys.exit(0)
if cmd != 'decide': sys.exit('usage: p2e_cost.py STATE add P R K [SRC] | decide')
x = [s['ratio'] for s in S['samples']]; n = len(x)
if n == 0: print('MORE n=0'); sys.exit(0)
m = st.median(x); mad = st.median([abs(v - m) for v in x]); s = max(1.4826 * mad, st.stdev(x) if n > 1 else 0.0, 0.01 * m); se = 1.2533 * s / math.sqrt(n)
lcb, ucb = m - 2 * se, m + 2 * se; old = S['state']
if old == 'probation':
    if n < NMIN: d = 'MORE'
    elif lcb >= 1.0 + H: d = 'ROUTE'
    elif ucb < 1.0 + H: d = 'KEEP'
    elif n < NMAX: d = 'MORE'
    else: d = 'KEEP'
    why = {'MORE': 'undecided' if n >= NMIN else 'n<nmin', 'ROUTE': 'lcb>=1+H', 'KEEP': 'ucb<1+H' if ucb < 1.0 + H else 'undecided_at_nmax'}[d]
elif old == 'route':
    d = 'KEEP' if m < 1.0 else 'ROUTE'; why = 'median<1_no_regression_exit' if d == 'KEEP' else 'median>=1_stay'
else: d = 'KEEP'; why = 'kept_until_next_version'
if d != 'MORE': S['state'] = d.lower()
S['history'].append({'n': n, 'median': m, 'lcb': lcb, 'ucb': ucb, 'decision': d, 'from': old}); save()
print('%s n=%d median=%.3f lcb=%.3f ucb=%.3f from=%s why=%s' % (d, n, m, lcb, ucb, old, why))
