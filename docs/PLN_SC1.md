# CeTTa supercompilation Phase 1a (sc-p1): staged PLN-kernel family

Task t-2026-12-04-cettapack-sc-p1-staging-v3 (v2 carried over). Branch hive/t-2026-12-04-cettapack-sc-p1-staging-v3,
based on the stage-2 branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2 at 7e6f5ab (main 37d4f13 does not
contain stage 2). CeTTa base a9b3a811 + patches 0013 (S2) and 0014 (this task, upstream/cetta-sc1/). PeTTaChainer
b0e24f9b, PeTTa lib e038e4db (image: bench/sc1/make_image.sh). Host: protomega2 (4 cores, shared, load1 about 6-7),
NOT vm2. cos (block answer 21:01) allowed timings here, labelled, with no rerun elsewhere.

## Summary
Ben asked for Phase 1a of the revised CeTTa supercompilation plan. The goal: compile the PLN knowledge base once per
static signature, cache the result, and answer later runs from the cache. The parts are done on branch
hive/t-2026-12-04-cettapack-sc-p1-staging-v3: deterministic exporter, signature and cache (python and C), exporter
speedup (w2 export 29.0 s -> 1.5 s in python, 0.08-0.12 s in C), in-process export patch 0014, lazy KB ingest,
partial-stream fallback rule, cost ledger, and a router with a whole-file gate. The router uses the cached kernel
for a file only if, every round, the routed run prints exactly what the chainer prints and is cheaper. Otherwise
it runs the chainer.

Exit tests, measured on protomega2 (shared, loaded; cos allowed this, not vm2):
- Met:
  - correctness: 12 files TV-equal, w3 byte-identical, w2 equal, w4 20/20 answers bit-exact
  - w3 196.9x (target >= 10x)
  - no workload below 0.95x (minimum 1.00x)
  - cold ledger for every workload; w2 export <= 3 s; break-even K = 1.05 runs for w3
  - invalidation 53/53, 0 stale
  - partial-stream fixture equal to plain
  - exporter determinism
- Missed: the overall warm target. The sum of medians is 2.08x against the >= 3.0x target (S2: 1.27x). Six files
  give the same TVs as the chainer but print different proof terms, so under today's byte-exact contract they stay
  on the chainer, together with w2 and flyingraven. Routing them needs a Phase 2 contract decision: compare TVs
  only, or make the kernel emit the chainer's proof terms.
- w4: the routed file answers all 20 queries bit-exact in about 0.2-0.3 s warm (3 s cold), against about
  1300 s for the chainer (S1, vm2). The whole-file capture the gate needs takes longer than the 20-min CeTTa cap,
  so it was not run, and w4 stays on the chainer until one ~22-min capture is allowed.
- Not done here: let/let* coverage, and linking the C signature check into cetta (today it is a separate 1-10 ms
  process).

## 1. What was built (Do 1-5, 8)
| Do | what | where | commit |
|---|---|---|---|
| 8 | deterministic exporter (insertion-ordered atom pool), identical dag/map under PYTHONHASHSEED 0/1/2/random | bench/s1/kernel/export_kb3.py, bench/sc1/det_export.sh, evidence/sc1-2026-12-04/do8 | 043e1a7 |
| 1 | binding-time signature (static: ordered non-query forms with query position markers, exporter, kernel build, TV lib, deny list; dynamic: the queries) + on-disk export cache (atomic rename) | bench/sc1/sigcache.py | 599efb1 |
| 1 (v3) | chainer build in the key (--chainer), needed because replayed static output depends on it | bench/sc1/sigcache.py | 1eccaa6 |
| 2a | exporter semi-naive grounding + constant index + fold memo: w2 export 29.0 s -> 1.5 s, 13/13 byte-identical | export_kb3.py | 1bc2819 |
| 2b | C port of export_kb3 (byte-identical on 15 + 74 programs; w2 219 ms) and CeTTa patch 0014: in-process export + load (cettapack_pln_export_load/1), e2e 15/15 equal answers vs file load | bench/sc1/cx, upstream/cetta-sc1/0014-*.patch | 19803f8 eece2b3 f0e7319 |
| 2c | C signature + cache (cpx_cache.c: same sha256 scheme as sigcache.py; t_cc driver) | bench/sc1/cpx | caf2c1f |
| 3 | lazy KB ingest: compileadds deferred into groups, each ingested at most once, only when a query falls back | bench/sc1/lazy (gen_lazy.py, pln_lazy.metta) | 2b5fc9a, fix e9c5212, e4301f7 |
| 4 | partial-stream fallback rule + fixture | bench/sc1/stream | 951436d a10ed93 |
| 5 | cost ledger + acceptance runner + whole-file gate | bench/sc1/accept, bench/sc1/lazy/run_gate.sh, mk_replay.py | d325b0b 1eccaa6 caf2c1f |

## 2. Router and whole-file gate (acceptance 7)
Per file, cold phase (once per static signature): signature, C or python export into the cache, the routed file
(gen_lazy.py: directive queries answered in place by `pln-qi`, kernel loaded lazily, compileadds deferred), and a
capture run. The capture run is the chainer-equivalent run of the whole file. It records the printed results of the
static compileadds so that warm runs replay them instead of re-running the chainer (cos answer 21:01, Q1 = yes).
The key covers the static forms, exporter, kernel build, TV lib, deny list and (v3) the PeTTaChainer image hash.

The router sends a file to the routed path only if both of these hold:
- Gate: in every round, the replayed routed file prints every line exactly as the chainer-only run, with the same
  rc, and the expanded capture equals plain.
- Cost (added in v3, c8320f6): round 1 replay plus the signature check is faster than the cold capture run. This
  uses only cold-phase data.

If either fails, the router runs the chainer-only program, plus the signature check.

Results (evidence/sc1-2026-12-04/v3/accept_final.summary.md; 3 paired rounds; brag from the rerun after e4301f7):
| file | gate | routed | router x vs chainer |
|---|---|---|---|
| s0_w3_benchgen | PASS | yes | 196.9 (69.9 s -> 0.36 s) |
| existential_residual | PASS | yes | 10.8 |
| toothbrush | PASS | yes | 10.5 |
| base_rate_acceptance_game | PASS (after e4301f7) | yes | 1.04 |
| flyingraven, s0_w2_wmtm, stationops_fold_inverse | PASS | no (cost) | 1.00 |
| deductionrevision, direct, machine_failure_inversion, raveninduction(_implication), smokes | FAIL | no | 1.00 |
Sum of medians: chainer 138.7 s, router 66.8 s, 2.08x. No file is below the 0.95x floor; the lowest is 1.00.
The router column uses the C signature check (t_cc HIT, 1-10 ms per process, csig.log). With the python sigcache
(70-290 ms) direct, raveninduction_implication and stationops would be at 0.87-0.89x
(accept_r3.summary.md). Caveat: t_cc is a separate C binary. It is not linked into cetta yet, so the router
overhead is measured standalone.

Why the gate fails: the kernel's answers carry different proof terms from the chainer's (e.g. merge/revision
argument order in direct), and in smokes/deductionrevision proof-term operator names. The file's own `!(test ...)`
compares whole `(: proof stmt tv)` atoms, so it fails at the first such answer and the run aborts (rc 1). TVs are
equal; see section 3.

## 3. TV equality of native answers (acceptance 1)
tveq.py turns every `!(test X Y)` whose X is a kernel query into a non-aborting compare. It checks the multiset of
(statement, TV) pairs, alpha-normalized, ignoring proofs. If neither side carries a TV annotation it compares the
raw values (RAW-EQ). Evidence: v3/tveq.txt.
- Equal on 12 files: deductionrevision 2/2, direct 3/3, flyingraven 3/3, raveninduction 1/1,
  raveninduction_implication 1/1, smokes 1/1, toothbrush 1/1, stationops 3/3 RAW-EQ (all 3 fell back to the chainer).
- machine_failure_inversion 2/4 exact, plus 2 set-equal: the kernel returns 2 distinct proofs with the same
  statement and TV, where the chainer keeps one. That is a duplicate in the answer stream, not a TV difference.
- brag, existential_residual and w3 have no kernel query inside a test (0/0). Their evidence is the byte-exact gate.

## 4. Acceptance run (bench/sc1/accept/accept.sh, summ.py)
Method (S2 4.5): fresh cetta process per run, arms interleaved per workload with the arm order alternating per round,
RUNS=3, medians. Host protomega2/vm2, shared: load1 at start 5.7 (13 workloads, 21:13) and 7.9 (w4, 21:28). No load1 < 4
window came. Logs: evidence/sc1-2026-12-04/v3/ (accept_r3.log, accept_r3b.log for the brag rerun after e4301f7,
csig.log, tveq.log, summary). Arms per round: plain (chainer-only program) | replay (routed file) | route (no replay) |
skel/load (setup split). The warm check is the C signature + cache lookup (bench/sc1/cpx t_cc, about 2 ms per process,
10 ms w3, 90 ms w4). The python sigcache.py check costs 70-350 ms per process and is shown in accept_r3.log.
Router: route iff whole-file gate PASS in all 3 rounds AND warm < chainer (cost check); else run the chainer-only program.

| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| deductionrevision | 3133 | 272 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 3135 | 1.00 | 0,0,0/1,1,1 |
| direct | 762 | 88 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 763 | 1.00 | 0,0,0/1,1,1 |
| existential_residual | 1252 | 116 | 10.79 | PASS PASS PASS | yes | 116 | 10.79 | 0,0,0/0,0,0 |
| flyingraven | 9213 | 9456 | 0.97 | PASS PASS PASS | no (cost) | 9215 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 1511 | 125 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1513 | 1.00 | 0,0,0/1,1,1 |
| raveninduction | 4133 | 99 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 4135 | 1.00 | 0,0,0/1,1,1 |
| raveninduction_implication_pettachainer | 1171 | 120 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1173 | 1.00 | 0,0,0/1,1,1 |
| s0_w2_wmtm | 22574 | 23296 | 0.97 | PASS PASS PASS | no (cost) | 22576 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 69910 | 355 | 196.93 | PASS PASS PASS | yes | 355 | 196.93 | 0,0,0/0,0,0 |
| smokes | 16619 | 279 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 16621 | 1.00 | 0,0,0/1,1,1 |
| stationops_fold_inverse | 516 | 591 | 0.87 | PASS PASS PASS | no (cost) | 518 | 1.00 | 0,0,0/0,0,0 |
| toothbrush | 1089 | 104 | 10.47 | PASS PASS PASS | yes | 104 | 10.47 | 0,0,0/0,0,0 |
| base_rate_acceptance_game_pettachainer | 6850 | 6593 | 1.04 | PASS PASS PASS | yes | 6593 | 1.04 | 0,0,0/0,0,0 |

Signature check in the router column: C t_cc HIT wall median (csig.sh)
Sum of medians: chainer 138733 ms, router 66817 ms -> 2.08x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| deductionrevision | 192 | 4203 | 89 | -13.0 | 2 | 3133 | 272 | n/a (not routed) |
| direct | 330 | 1200 | 62 | -25.0 | 3 | 762 | 88 | n/a (not routed) |
| existential_residual | 277 | 1378 | 42 | -5.0 | 5 | 1252 | 116 | 1.46 |
| flyingraven | 175 | 9382 | 1 | 3121.3 | 3 | 9213 | 9456 | n/a (not routed) |
| machine_failure_inversion | 180 | 1346 | 12 | 5.5 | 4 | 1511 | 125 | n/a (not routed) |
| raveninduction | 154 | 5212 | -2 | 12.0 | 1 | 4133 | 99 | n/a (not routed) |
| raveninduction_implication_pettachainer | 214 | 1130 | -34 | 6.0 | 1 | 1171 | 120 | n/a (not routed) |
| s0_w2_wmtm | 166 | 0 | nan | nan | 14 | 22574 | 23296 | n/a (not routed) |
| s0_w3_benchgen | 783 | 72460 | 43 | 7.0 | 3 | 69910 | 355 | 1.05 |
| smokes | 112 | 14641 | -79 | 171.0 | 1 | 16619 | 279 | n/a (not routed) |
| stationops_fold_inverse | 153 | 638 | -43 | 168.3 | 3 | 516 | 591 | n/a (not routed) |
| toothbrush | 140 | 1134 | 23 | -22.0 | 1 | 1089 | 104 | 1.29 |
| base_rate_acceptance_game_pettachainer | 109 | 6481 | 664 | nan | 0 | 6850 | 6593 | 25.64 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  deductionrevision export_py=122.7 cexport_run=102 empty=80 sig_hit=216 (inner 99.1)
  direct export_py=71.8 cexport_run=197 empty=94 sig_hit=187 (inner 93.9)
  existential_residual export_py=214.4 cexport_run=125 empty=60 sig_hit=293 (inner 140.1)
  flyingraven export_py=68.7 cexport_run=38 empty=82 sig_hit=77 (inner 40.5)
  machine_failure_inversion export_py=99.1 cexport_run=29 empty=15 sig_hit=90 (inner 54.9)
  raveninduction export_py=219.2 cexport_run=30 empty=5 sig_hit=231 (inner 110.9)
  raveninduction_implication_pettachainer export_py=208.0 cexport_run=29 empty=19 sig_hit=147 (inner 99.5)
  s0_w2_wmtm export_py=1504.7 cexport_run=131 empty=7 sig_hit=77 (inner 43.0)
  s0_w3_benchgen export_py=251.7 cexport_run=50 empty=6 sig_hit=140 (inner 95.5)
  smokes export_py=71.5 cexport_run=41 empty=8 sig_hit=86 (inner 42.7)
  stationops_fold_inverse export_py=62.4 cexport_run=45 empty=6 sig_hit=76 (inner 42.7)
  toothbrush export_py=175.5 cexport_run=29 empty=6 sig_hit=76 (inner 41.1)
  base_rate_acceptance_game_pettachainer export_py=96.0 cexport_run=29 empty=7 sig_hit=75 (inner 40.9)

### w4 (bench/sc1/accept/w4_route.sh, v3/w4_route.log, a8da035)
Routed file (20 directive queries in place, compileadds deferred, kernel loaded lazily), RUNS=3:
- rc 0 in every round; 2954 ms in round 1 (cold page cache), then 196 and 285 ms. r1 and r3 stdout byte-identical.
- All 20 answers are bit-exact, compared as IEEE doubles (w4cmp2.py), with the S1 kernel reference in every round.
  In S1 that reference was 20/20 bit-exact against the chainer over 3 rounds, on the same w4 file (sha 45a0711a).
- Against the S1 chainer median of 1292.5 s (vm2), that is roughly 4500x. This compares across hosts, and the routed
  file does not print the chainer's 52,420 compileadd result lines (52,441 stdout lines vs 21).
- The whole-file gate was NOT run for w4. It needs one chainer-equivalent capture (S1: 1132-1292 s), which is over the
  20-min CeTTa cap. The v3 capture started 21:28:40 and was killed at ~19 min with no output
  (v3/w4_capture_killed.txt). Under the gate rule the router keeps w4 on the chainer today. Also, the plain stdout is
  not sha-equal (compileadd lines), so a byte gate would fail unless the contract compares answer lines only.

### Acceptance items
| # | item | result |
|---|---|---|
| 1 | correctness | Routed files are byte-identical to the chainer by the gate. Kernel answers TV-EQ (bench/sc1/accept/tveq.py, proofs ignored): deductionrevision 2/2, direct 3/3, flyingraven 3/3, raveninduction 1/1, raveninduction_impl 1/1, smokes 1/1, toothbrush 1/1, machine_failure_inversion 2/4 exact + 2 with a duplicated answer (kernel returns the same (stmt, TV) twice, chainer once). w3 3/3 byte-identical (gate PASS). w2 equals production b100 (chainer-only, gate PASS). w4: w4 20/20 bit-exact (IEEE) vs the S1 kernel ref |
| 2 | warm sum of medians >= 3.0x | **not met: 2.08x** (138.7 s -> 66.8 s). Above the 2.0x stop line. The gap is the gate, not kernel speed (section 5) |
| 3 | w3 >= 10x, w4 >= 100x, none < 0.95x | w3 196.9x; w4 about 4500x vs the S1 chainer (cross-host, answers only, not gated; see w4 above); lowest router ratio 1.00x (non-routed files run the chainer program + about 2 ms signature check). Without the cost check, stationops (0.87x), flyingraven and w2 (0.97x) would be routed slower |
| 4 | cold: ledger, w2 in-process export <= 3 s, K <= 2 for w3/w4 | ledger table above; w2 C export 80 ms (t_cc cold) / 124 ms (0014 in-process export run minus empty run); w3 K = 1.05; w4 not measured: no capture under the 20-min cap; estimate K about 1.0 (Vs about B) |
| 5 | invalidation | 53/53 (50 single-atom KB edits, 1 rule edit, 1 kernel rebuild, 1 chainer source edit), 0 stale HITs, control keeps the key (evidence/sc1-2026-12-04/v3/invalidation_chainer.json) |
| 6 | partial-stream fixture | 4/4 arms answer-equal to plain, no duplicates, nothing missing; mismatch refused (bench/sc1/stream/RESULTS.md) |
| 7 | whole-file gate | per file above. PASS: existential_residual, flyingraven, s0_w2_wmtm, s0_w3_benchgen, stationops_fold_inverse, toothbrush, base_rate_acceptance_game. FAIL: deductionrevision, direct, machine_failure_inversion, raveninduction, raveninduction_impl, smokes (proof-term operand order; TVs equal). Forced-fallback fixture PASS (w3, deductionrevision, smokes). Capture expanded == plain byte for byte in every round of every workload |
| 8 | exporter determinism | identical dag/map under PYTHONHASHSEED 0, 1, 2 and random (043e1a7, evidence/sc1-2026-12-04/do8) |
| - | vs PeTTa | pending: the petta-baseline task has not landed |

## 5. Re-profile: where the warm gain goes
- The kernel path is fast wherever it answers: on the 6 gate-failing files the replay arm runs in 88-279 ms against 0.76-16.6 s
  for the chainer (it aborts at the first failed `test`, so this is an upper-bound speed, not a valid run). If those 6
  were routed-exact, the router sum would be about 138.7 s -> 40.5 s (about 3.4x).
- Why they fail: the kernel's proof terms list `merge/revision` operands in a fixed order. The chainer's order depends on
  the search context: in smokes it is the same in ctx 0 and reversed in ctx 1, and in deductionrevision it is reversed
  in ctx 2. The TVs are bit-equal. Under the default contract (ordered stream, byte-identical, proofs included), these files
  must stay on the chainer. Plan Phase 2 (contracts) is the place for either a proof-order model that matches the
  chainer, or an opt-in "final TV per query, proofs not printed" contract for callers that never read proofs (plan decision 4).
- flyingraven and stationops are all-fallback (deny list / Compute forms), so routing them only adds replay and load
  cost. w2 is chainer-only by decision (a). Together these three are 32.3 s of the 66.8 s router total.
- Setup terms Di and Tij are below the noise of this host (+-100 ms at load 6-8), so several medians come out negative.
  They are reported as measured, not fitted.

