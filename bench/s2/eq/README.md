# bench/s2/eq: S2 equivalence + paired timing harness

## run_eq.sh
RUNS=3 TIME_BIN=<gnu time> INPROC_IMG=<image dir with cetta built from upstream/ S2 PLN patches> \
  [INPROC_ENV='VAR=1 ...'] [INPROC_BUILD=<build .time file>] bench/s2/eq/run_eq.sh OUTDIR [w1 w2 w3 w4]
- Arms: chainer = build/s0/image-base (unpatched CeTTa a9b3a811 + 0001-0004, PeTTaChainer b0e24f9b);
  inproc = patched cetta. Out-of-scope queries fall back to the chainer inside the same process, and their time
  is counted in the inproc arm. No query is dropped.
- Each run is a cold process per example. Rounds are paired, and the arm order alternates (odd rounds: chainer
  first). Build time is recorded separately (env.txt inproc_build_time).
- Output: OUTDIR/{chainer,inproc}/rN/<ex>.{stdout,stderr,exit,time}, env.txt (HEAD, binary sha256s, host), log.txt.

## check_eq.py OUTDIR [RUNS]
- inproc stdout must equal chainer stdout line by line, IEEE-exact (trace lines cpu-fire/cpu-out/fold-fire/fold-commit
  are ignored).
- A differing line is accepted only for the KNOWN_DIFFS examples, i.e. the search-dependent base rates traced in
  ../trace/STEP2_SUMMARY.md (flyingraven Sam; w2 Q1/Q4). For these it prints both values. No tolerance is applied.
- Routing: inproc stderr lines matching ROUTE_RE (default '^\(pln-route (kernel|chainer)') are counted per
  example. A round with 0 routing lines is refused, because it means the primitive was inactive.
- Exit 1 on any unexplained diff, missing file, nonzero exit, or missing routing.

## Checker canaries (2026-12-01, on a copy of S1 evidence w1k3_r3 chainer/r1)
| canary | input | result |
|---|---|---|
| c1 | identical arms + 1 routing line per example | 11 SAME, rc 0 |
| c2b | one STV in direct.stdout mutated by 1 ulp-digit | DIFF r1:direct, shows the differing pair, rc 1 |
| c3 | routing lines removed | NO ROUTING LINES, rc 1 |

## run_eq.sh pilot (sanity gate, 2026-12-01 12:49)
ONLY=direct RUNS=1 w1, BASE_IMG = INPROC_IMG = unpatched image-base (pln-s1), TIME_BIN=pln-s1/shim/gnutime:
chainer exit 0 (1.15 s), inproc exit 0 (1.24 s); check_eq.py -> direct SAME, "NO ROUTING LINES", rc 1 (expected:
the unpatched binary has no primitive, so the checker must refuse). Real runs need INPROC_IMG = the step-3 patched image.
Note: bash reads scripts incrementally; do not edit run_eq.sh while a run is in progress (a pilot at 12:37 broke that way).

## sum_eq.py OUTDIR [RUNS]
Per example: median wall seconds (GNU time %e) for each arm over RUNS paired rounds, plus the ratio chainer/inproc.
Suite: the sum of the per-example medians, reported run-only and with the build included (env.txt inproc_build_time added
to the inproc total). Any missing or unparsable time file, or nonzero exit, gives REFUSED for that example and exit 1.
Canaries (synthetic OUTDIR, 2026-12-01 12:54):
| canary | input | result |
|---|---|---|
| s1 | a: chainer 3,1,2 / inproc 1,1,1; b: 10,20,30 / 2,4,3; build 1.0 | medians 2/1 (2.0x), 20/3 (6.7x); suite 5.5x run-only, 4.4x build included; rc 0 |
| s2 | one inproc round of b exits 1 | b REFUSED (exit), rc 1 |
