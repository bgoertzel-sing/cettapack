# sc-p1 Do 3: lazy KB ingest (host protomega2, build-scp1 cetta a9b3a811+0014, 2026-12-04 18:10-18:18 UTC)
Generator: gen_lazy.py EXAMPLE DAG MAP PROTO2_OUT PREFIX -> PREFIX.eager.metta (S2 in-place wrapper),
PREFIX.lazy.metta (compileadds moved into sidecar groups PREFIX.g<i>.metta, imported in order, once,
only when a query falls back to the chainer; pln_lazy.metta). Runner: run_lazy.sh NAME...
Route lines = the `(route native|chainer ...)` lines of stdout; ROUTE_EQ = byte-identical eager vs lazy.

| example | eager ms | lazy ms | routes | native/chainer |
|---|---|---|---|---|
| smokes | 298 | 76 | EQ | 1/0 |
| deductionrevision | 202 | 76 | EQ | 2/0 |
| s0_w3_benchgen (3957 compileadds) | 21800 | 79 | EQ | 3/0 |

Forced fallback (native lookup returns nothing, so every query goes to the chainer and ingests its groups):
| example | eager ms | lazy ms | routes |
|---|---|---|---|
| s0_w3_benchgen | 31517 | 4584 | EQ, 3x (route chainer ()) |
| smokes, deductionrevision | rc=2 both | rc=2 both | chainer error, see below |

- w3: the plain program (no wrapper) also returns () x3 at 1000 steps (24.7 s, rc 0), so the lazy fallback
  matches plain. The lazy fallback is faster because import! of the group file does not print the 3957
  compileadd results.
- smokes/deductionrevision chainer arm fails on THIS cetta build even in the plain program:
  `nb_getval ctxid` existence_error under `if-error-number` (compile.metta nextctx). `if-error-number` is not
  defined in the image or the cetta-src petta lib (only in a test fixture). Pre-existing, not caused by lazy
  ingest; S2 timings used a different cetta (protomega img-s2). Fallback correctness for these two needs that
  cetta or a fixed prelude.
- Single-run single-host timings, not vm2. Not the acceptance timing run.
