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

## v3 fix (2026-12-04 20:45-21:00 UTC, task t-2026-12-04-cettapack-sc-p1-staging-v3)
Bug: in the forced-fallback runs the lazy wrapper's chainer returned `()` where the eager one returned answers
(also in the full image tmp/scp1/img2, so this was not the lib-overlay/ctxid problem).
Cause, isolated with three probes in img2 (tmp/scp1/img2/examples/dbg5/dbg6/dbg7):
- dbg5: `import!` of the group file (top-level `!(compileadd ...)` directives) from inside a function, then the
  query: `()`.
- dbg6: the same nested `import!` of a file with `!(println! ..)`, `!(add-atom ..)` and a plain atom: all three
  take effect, so nested import does run directives.
- dbg7: the same 10 compileadds called from a function body (`let*` over `(collapse (compileadd ..))`), then
  the query: the eager answer.
So compileadd run as a directive of a nested-imported file does not reach the chainer KB, while compileadd
called from a function does. (Why: not traced into CeTTa's import/module context; the fix does not need it.)
Fix: a group file now holds definitions `(= (pln-deferred G J) (compileadd ...))`, J = 0..N-1 in file order.
On the first fallback, `pln-ingest-group` imports the definitions and then calls them in order
(`pln-run-deferred`), each group at most once. The wrapper passes `("<group file>" N)` per group.

Forced fallback after the fix (img2, CETTA_PETTA_SEARCH_MACHINE=1, one run each, host load ~7 on 4 cores):
| example | eagerfb ms | lazyfb ms | routes |
|---|---|---|---|
| smokes | 20503 | 21894 | ROUTE_EQ, 1 chainer |
| deductionrevision | 4147 | 2373 | ROUTE_EQ, 2 chainer |
| s0_w3_benchgen | 90297 | 83425 | ROUTE_EQ, 3 chainer (all `()`, as the plain program) |
Logs: tmp/scp1/lazy/fb_v3b.log, fb_v3c.log; route files tmp/scp1/lazy/o/*.route.
Native path after the fix (same host, one run each): smokes 418/92 ms, deductionrevision 313/107 ms,
s0_w3_benchgen 51288/240 ms (eager/lazy), all ROUTE_EQ (tmp/scp1/lazy/nat_v3c.log). The eager arm also slowed
from 21.8 s to 51.3 s between runs, which reflects host load, so treat these as indicative only. The vm2 timing run is pending.
