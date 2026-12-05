# CeTTa supercompilation Phase 1a (sc-p1): staged PLN-kernel family

Task t-2026-12-04-cettapack-sc-p1-staging-v3 (v2 carried over). Branch hive/t-2026-12-04-cettapack-sc-p1-staging-v3,
based on the stage-2 branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2 at 7e6f5ab (main 37d4f13 does not
contain stage 2). CeTTa base a9b3a811 + patches 0013 (S2) and 0014 (this task, upstream/cetta-sc1/). PeTTaChainer
b0e24f9b, PeTTa lib e038e4db (image: bench/sc1/make_image.sh). Host: protomega2 (4 cores, shared, load1 about 6-7 in v3, 9-11 in the v3.1 re-run),
NOT vm2. cos (block answer 21:01) allowed timings here, labelled, with no rerun elsewhere.

## Summary
Ben asked for Phase 1a of the revised CeTTa supercompilation plan. The goal: compile the PLN knowledge base once per
static signature, cache the result, and answer later runs from the cache. The parts are built on branch
hive/t-2026-12-04-cettapack-sc-p1-staging-v3: deterministic exporter, signature and cache (python and C), exporter
speedup (w2 export 29.0 s -> 1.0-1.5 s in python, 0.08-0.12 s in C), in-process export patch 0014, lazy KB ingest,
partial-stream fallback rule (fixture), cost ledger, and a router with a whole-file gate.

Review 1 failed. Its main points were these:
- The measured router checked a weaker key than cos's replay condition.
- The native TV-equality count included chainer answers.
- Some evidence files contradicted the report.
This version (v3.1) fixes them. The router's C check now keys on the cetta binary, the PeTTaChainer image, the TV
lib, the deny list and the exporter build. It also checks the stored sha of the captured replay file. The whole
acceptance was re-run with that check (section 0 maps each finding to its fix).

Exit tests, measured on protomega2 (shared, load1 about 8-12; cos allowed this host):
- Met:
  - w3 216.6x (target >= 10x), break-even K = 1.01
  - w4 391x routed, gate 3/3 (target >= 100x; 276x against the S1 chainer median), K = 1.01
  - routed files byte-identical to the chainer (gate, 3 rounds)
  - w2 C export 114 ms (<= 3 s)
  - invalidation 53/53, and the C key canary 10/10
  - exporter determinism
  - partial-stream fixture (standalone)
- Not met:
  - warm sum of medians 2.15x (target >= 3.0x). Six files give the same TVs as the chainer but print different
    proof terms, so under today's byte-exact contract they stay on the chainer. Routing them needs a Phase 2 contract
    decision: compare TVs only, or make the kernel emit the chainer's proof terms.
  - floor: stationops 0.94x (< 0.95x). The full-key check costs about 1 ms of work, but as a separate process on
    this loaded host it took about 50 ms against an 0.8 s file.
  - native TV equality: 11/13 exact, 2 set-equal with a duplicate proof (machine_failure_inversion).
- Not done here: let/let* coverage, linking the C check into cetta (it is a separate process, about 1 ms of work, 2-60 ms wall per run
  under this load), and separating the query hash from the export (a changed query is a cache miss today).

## 0. Review 1 (failed) and what changed in v3.1
| # | finding | what I did | evidence |
|---|---|---|---|
| 2 | the measured router checked a weaker key than cos's replay condition | C check (bench/sc1/cpx/cpx_cache.c, t_cc) now keys on: static forms + queries, exporter = the C exporter build (running executable), kernel = the cetta binary (`--kernel $IMG/cetta`), chainer = PeTTaChainer image (every .metta in the image dir and lib/, same scheme as sigcache.py --chainer), TV lib (`$IMG/tv_formulas.metta`), deny list. File ids are content sha256, memoised by the file's stat tuple incl. ctime_ns (a write always changes ctime, so the memo cannot hand back a stale hash). Every component except the exporter id equals sigcache.py's (14/14 workloads incl. w4). The captured replay file's sha256 is stored in the cache entry (`t_cc put`) and every warm check hashes the file about to run; a mismatch gives NOREPLAY and the router runs the chainer. accept.sh now uses this check (and passes --chainer/--tvlib to sigcache.py), and the whole acceptance was re-run with it | v3.1/c_vs_py_export.txt (C entries' dag/map = python's, 13/13), v3/canary_key.log (10/10: cetta, chainer lib, chainer root, TV lib, deny, KB edits -> new key; changed replay -> NOREPLAY; unchanged -> HIT), v3/cmp_key.log, v3.1/ |
| 3 | acceptance 1 counted chainer answers as native | recount below: a test counts as native only if the file keeps proof facts after the deny list and the query has no fallback marker; flyingraven (deny list drops all its proof facts; route arm takes the chainer's 7.7-12.7 s) and stationops (3/3 fallback markers) are chainer answers. Native exact TV-EQ: 11 of the 13 tests the kernel answers (deductionrevision 2, direct 3, machine_failure_inversion 2, raveninduction 1, raveninduction_implication 1, smokes 1, toothbrush 1); the other 2 (machine_failure_inversion) are set-equal with a duplicate proof. 6 more tests are TV-equal but answered by the chainer (flyingraven 3, stationops 3). flyingraven's fallback marker is missing, but a debug run confirms no proof facts and an empty native answer (v3.1/flyingraven_fallback_dbg.txt) | v3/tveq.txt, v3.1/o/*.gen.log |
| 4 | evidence contradicts the report | w4: rounds 2 and 3 stdout committed; all 3 rounds rechecked with the committed w4cmp2.py: 20/20 bit-exact each, r1 = r2 = r3 byte-identical (v3/w4_recheck.log). w4_route.log's bit_exact=0 came from an earlier draft of w4cmp2.py used in that run. tveq.log is run_tveq.sh's own output for the 21:28 outputs, checked with tveq.py before 668d954 added the raw compare for answers that are numbers, not TVs (stationops prints numbers: kernel=0 expected=0 -> DIFF 0/3). tveq.txt is the same outputs re-checked with 668d954 (RAW-EQ 3/3). Both list stationops's 3 fallbacks. gen.log files (deny-list drops, now with `kept N`) are committed for the re-run | v3/w4_recheck.log, v3/w4_route.r{1,2,3}.stdout, v3.1/o/*.gen.log |
| 5 | brag "routed" row is vacuous | summ.py: a file is routed only if it has kernel queries and keeps proof facts (else "no (no native answer)"); brag and stationops are no longer counted as routed | v3.1 summary |
| 6 | binding-time goal not realized | stated: the key is static signature + hash of the query forms (the exporter writes Q lines into the dag), so a changed query is a MISS and needs a new export and cold capture. Separating the query hash from the export is Phase 2 work | section 2 |
| 7 | minor | partial-stream rule is a standalone fixture, not wired into pln-qi (all-or-nothing today); forced-fallback gate ran on 3 workloads; C port warnings are misleading-indentation only. w4 capture: cos allowed one capture of up to 40 min (block 00:35, answer 00:36); it ran in v3.1 (section 4) | sections 1, 4 |
| 1 | exit tests 2-4 not met | after the full-key re-run: the warm sum (2.15x) and the 0.95x floor (stationops 0.94x) are still not met; w3 216.6x with K 1.01; w4 in section 4 | section 4 |

## 1. What was built (Do 1-5, 8)
| Do | what | where | commit |
|---|---|---|---|
| 8 | deterministic exporter (insertion-ordered atom pool), identical dag/map under PYTHONHASHSEED 0/1/2/random | bench/s1/kernel/export_kb3.py, bench/sc1/det_export.sh, evidence/sc1-2026-12-04/do8 | 043e1a7 |
| 1 | binding-time signature (static: ordered non-query forms with query position markers, exporter, kernel build, TV lib, deny list; dynamic: the queries) + on-disk export cache (atomic rename) | bench/sc1/sigcache.py | 599efb1 |
| 1 (v3) | chainer build in the key (--chainer), needed because replayed static output depends on it | bench/sc1/sigcache.py | 1eccaa6 |
| 2a | exporter semi-naive grounding + constant index + fold memo: w2 export 29.0 s -> 1.5 s, 13/13 byte-identical | export_kb3.py | 1bc2819 |
| 2b | C port of export_kb3 (byte-identical on 15 + 74 programs; w2 219 ms) and CeTTa patch 0014: in-process export + load (cettapack_pln_export_load/1), e2e 15/15 equal answers vs file load | bench/sc1/cx, upstream/cetta-sc1/0014-*.patch | 19803f8 eece2b3 f0e7319 |
| 2c | C signature + cache (cpx_cache.c: same sha256 scheme as sigcache.py; t_cc driver) | bench/sc1/cpx | caf2c1f |
| 2c (v3.1) | full replay key in the C check (cetta binary, PeTTaChainer image, TV lib, deny, exporter build; stat-memoised content ids) + replay sha in the cache entry (t_cc put / NOREPLAY); canary_key.sh, cmp_key.sh | bench/sc1/cpx | b97d5df |
| 3 | lazy KB ingest: compileadds deferred into groups, each ingested at most once, only when a query falls back | bench/sc1/lazy (gen_lazy.py, pln_lazy.metta) | 2b5fc9a, fix e9c5212, e4301f7 |
| 4 | partial-stream fallback rule + fixture | bench/sc1/stream | 951436d a10ed93 |
| 5 | cost ledger + acceptance runner + whole-file gate | bench/sc1/accept, bench/sc1/lazy/run_gate.sh, mk_replay.py | d325b0b 1eccaa6 caf2c1f |

## 2. Router and whole-file gate (acceptance 7)
Per file, cold phase (once per key): signature, C or python export into the cache, the routed file (gen_lazy.py:
directive queries answered in place by `pln-qi`, kernel loaded lazily, compileadds deferred), and a capture run.
The capture run is the chainer-equivalent run of the whole file. It records the printed results of the static
compileadds so that warm runs replay them instead of re-running the chainer (cos answer 21:01, Q1 = yes). Query
answers are never replayed.

Key (v3.1, review 1). The router's check is the C t_cc (bench/sc1/cpx/cpx_cache.c). It hashes these components:
- static forms with query position markers, and the query forms (dyn)
- exporter: the C exporter build, i.e. the running executable
- kernel: the cetta binary (`$IMG/cetta`)
- chainer: the PeTTaChainer image (every .metta in the image dir and lib/)
- TV lib: `$IMG/tv_formulas.metta`
- deny list

Each id is a content sha256, memoised by the file's stat tuple including ctime_ns. Every component except the
exporter equals sigcache.py's (cmp_key.log, 14/14). Any difference gives a new key, so no replay. After the
capture, `t_cc put` stores the replay file's sha256 in the cache entry. Every warm check hashes the file about to
run. If it is missing or changed, the result is NOREPLAY and the router runs the chainer (canary_key.log 10/10).

Binding time (review 1 finding 6): the query forms are part of the key, because the exporter writes Q lines into
the dag. A changed query is a MISS that needs a new export and a new cold capture. Separating them is Phase 2.

The router sends a file to the routed path only if all of these hold:
- Gate: in every round, the replayed routed file prints every line exactly as the chainer-only run, with the
  same rc, and the expanded capture equals plain.
- Key: the full-key check HITs with a valid replay sha in every round.
- Native: the file has kernel queries and keeps proof facts after the deny list. Otherwise the "routed" run is
  the chainer's own (brag, flyingraven, stationops).
- Cost (v3, c8320f6): round 1 replay plus the check is faster than the cold capture run.

Otherwise the router runs the chainer-only program, plus the check.

Results (v3.1 full-key re-run, evidence/sc1-2026-12-05/v3.1/summary.md; 3 paired rounds):
| file | gate | routed | router x vs chainer |
|---|---|---|---|
| base_rate_acceptance_game_pettachainer | PASS | no (cost) | 0.99 |
| deductionrevision | FAIL FAIL FAIL | no | 0.98 |
| direct | FAIL FAIL FAIL | no | 1.00 |
| existential_residual | PASS | yes | 17.99 |
| flyingraven | PASS | no (cost) | 1.00 |
| machine_failure_inversion | FAIL FAIL FAIL | no | 0.97 |
| raveninduction | FAIL FAIL FAIL | no | 1.00 |
| raveninduction_implication_pettachainer | FAIL FAIL FAIL | no | 1.00 |
| s0_w2_wmtm | PASS | no (cost) | 1.00 |
| s0_w3_benchgen | PASS | yes | 216.61 |
| smokes | FAIL FAIL FAIL | no | 1.00 |
| stationops_fold_inverse | PASS | no (cost) | 0.94 |
| toothbrush | PASS | yes | 5.45 |
Sum of medians: chainer 164786 ms, router 76796 ms -> 2.15x. Lowest router x: 0.94 (stationops_fold_inverse).
brag, flyingraven and stationops would also fail the native rule (kept 0 or no kernel query); the cost rule
already keeps them on the chainer. **The 0.95x floor is missed by stationops, at 0.94x** (812 ms chainer + 51 ms
check). The check's own work is about 1.1 ms (t_cc's in-process timer). The rest is starting a separate process
on a host at load 9-11: in the run, per-round check walls are bimodal, 2-4 ms or 36-87 ms
(v3.1/check_cost.txt). Linking the check into cetta (not done here) would remove that process start.

Why the gate fails: the kernel's answers carry different proof terms from the chainer's (e.g. merge/revision
argument order in direct), and in smokes/deductionrevision proof-term operator names. The file's own `!(test ...)`
compares whole `(: proof stmt tv)` atoms, so it fails at the first such answer and the run aborts (rc 1). TVs are
equal; see section 3.

## 3. TV equality of native answers (acceptance 1)
tveq.py turns every `!(test X Y)` whose X is a kernel query into a non-aborting compare. It checks the multiset of
(statement, TV) pairs, alpha-normalized, ignoring proofs, and compares raw values when neither side has a TV
(RAW-EQ). Evidence: v3/tveq.txt (tveq.py 668d954 on the 21:28 outputs). Review 1 recount: a test counts as
native only if the file keeps proof facts after the deny list (gen.log `kept N` > 0) and the query has no fallback
marker.
- Native and exactly TV-equal: 11 of the 13 native tests. They are deductionrevision 2/2, direct 3/3,
  machine_failure_inversion 2/4, raveninduction 1/1, raveninduction_implication 1/1, smokes 1/1 and toothbrush 1/1.
- machine_failure_inversion's other 2 tests are set-equal only: the kernel returns 2 distinct proofs with the same
  statement and TV, where the chainer keeps one. That is a duplicate in the answer stream, not a TV difference.
- Chainer answers, not counted as native: flyingraven 3 (the deny list drops both of its proof facts, kept 0; the
  route arm takes the chainer's 7.7-12.7 s) and stationops 3 (3 fallback markers). A debug run of the same file (v3.1/
  flyingraven_fallback_dbg.txt) shows no pln-proof atoms and pln-native-any returning (), so all 3 answers are
  the chainer's. The pln-fell-back marker is still absent after the run. Something on this file's chainer path
  drops or never commits it; I did not trace it further.
- brag, existential_residual and w3 have no kernel query inside a test (0/0). Their evidence is the byte-exact gate.
- So acceptance 1 is 11/13 exact on native answers (the order asked for exact equality on every native answer):
  **not fully met**, because of the 2 duplicate answers.

## 4. Acceptance run (bench/sc1/accept/accept.sh, summ.py)
Method (S2 4.5): fresh cetta process per run, arms interleaved per workload with the arm order alternating per round,
RUNS=3, medians. v3.1 re-run (review 1) under the full key: 2026-12-05 00:32, host protomega2, shared, load1 8.9 (1-min; 15-min 10.4)
at start (no load1 < 4 window). Logs: evidence/sc1-2026-12-05/v3.1/ (log.txt, summary.md, o/*.gen.log, o/*.sig).
Arms per round: plain (chainer-only program) | replay (routed file, after the full-key C check) | route (no
replay) | skel/load (setup split). The replay arm's sig_ms is the full-key t_cc check: signature, the component
ids, and a full sha256 of the replay file. If that check is not a HIT, the arm runs the chainer-only program
(router behaviour). The v3 numbers (evidence/sc1-2026-12-04/v3) used the weaker C check and are superseded.

| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 8295 | 8452 | 0.98 | PASS PASS PASS | no (cost) | 8338 | 0.99 | 0,0,0/0,0,0 |
| deductionrevision | 2969 | 227 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 3019 | 0.98 | 0,0,0/1,1,1 |
| direct | 673 | 103 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 675 | 1.00 | 0,0,0/1,1,1 |
| existential_residual | 2393 | 133 | 17.99 | PASS PASS PASS | yes | 133 | 17.99 | 0,0,0/0,0,0 |
| flyingraven | 11525 | 10585 | 1.09 | PASS PASS PASS | no (cost) | 11564 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 1515 | 212 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 1555 | 0.97 | 0,0,0/1,1,1 |
| raveninduction | 4798 | 155 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 4813 | 1.00 | 0,0,0/1,1,1 |
| raveninduction_implication_pettachainer | 878 | 101 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 880 | 1.00 | 0,0,0/1,1,1 |
| s0_w2_wmtm | 25219 | 32329 | 0.78 | PASS PASS PASS | no (cost) | 25222 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 85127 | 393 | 216.61 | PASS PASS PASS | yes | 393 | 216.61 | 0,0,0/0,0,0 |
| smokes | 18995 | 311 | n/a (replay rc!=0) | FAIL FAIL FAIL | no | 19050 | 1.00 | 0,0,0/1,1,1 |
| stationops_fold_inverse | 812 | 996 | 0.82 | PASS PASS PASS | no (cost) | 863 | 0.94 | 0,0,0/0,0,0 |
| toothbrush | 1587 | 291 | 5.45 | PASS PASS PASS | yes | 291 | 5.45 | 0,0,0/0,0,0 |

Signature check in the router column: per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)
Sum of medians: chainer 164786 ms, router 76796 ms -> 2.15x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 136 | 6670 | -651 | nan | 0 | 8295 | 8452 | n/a (not routed) |
| deductionrevision | 162 | 2169 | 38 | 10.0 | 2 | 2969 | 227 | n/a (not routed) |
| direct | 72 | 664 | 40 | -5.3 | 3 | 673 | 103 | n/a (not routed) |
| existential_residual | 162 | 2136 | -4 | 0.2 | 5 | 2393 | 133 | 1.02 |
| flyingraven | 163 | 9996 | -38 | 3494.0 | 3 | 11525 | 10585 | n/a (not routed) |
| machine_failure_inversion | 344 | 1291 | -53 | -1.8 | 4 | 1515 | 212 | n/a (not routed) |
| raveninduction | 215 | 6183 | -38 | 43.0 | 1 | 4798 | 155 | n/a (not routed) |
| raveninduction_implication_pettachainer | 71 | 880 | -8 | -1.0 | 1 | 878 | 101 | n/a (not routed) |
| s0_w2_wmtm | 155 | 0 | nan | nan | 14 | 25219 | 32329 | n/a (not routed) |
| s0_w3_benchgen | 1550 | 83788 | -63 | -83.0 | 3 | 85127 | 393 | 1.01 |
| smokes | 190 | 20233 | 34 | 67.0 | 1 | 18995 | 311 | n/a (not routed) |
| stationops_fold_inverse | 192 | 1006 | -64 | 271.0 | 3 | 812 | 996 | n/a (not routed) |
| toothbrush | 309 | 2714 | 62 | 61.0 | 1 | 1587 | 291 | 2.33 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=123.6 cexport_run=29 empty=6 sig_hit=78 (inner 44.8)
  deductionrevision export_py=68.6 cexport_run=31 empty=6 sig_hit=74 (inner 42.4)
  direct export_py=85.7 cexport_run=28 empty=7 sig_hit=86 (inner 47.0)
  existential_residual export_py=169.8 cexport_run=27 empty=8 sig_hit=96 (inner 54.8)
  flyingraven export_py=83.5 cexport_run=88 empty=61 sig_hit=95 (inner 48.0)
  machine_failure_inversion export_py=164.4 cexport_run=164 empty=76 sig_hit=300 (inner 147.8)
  raveninduction export_py=68.5 cexport_run=119 empty=42 sig_hit=103 (inner 46.2)
  raveninduction_implication_pettachainer export_py=71.1 cexport_run=27 empty=5 sig_hit=84 (inner 41.5)
  s0_w2_wmtm export_py=1168.3 cexport_run=152 empty=38 sig_hit=98 (inner 62.6)
  s0_w3_benchgen export_py=993.2 cexport_run=56 empty=5 sig_hit=288 (inner 209.2)
  smokes export_py=370.0 cexport_run=30 empty=5 sig_hit=117 (inner 55.7)
  stationops_fold_inverse export_py=65.4 cexport_run=100 empty=65 sig_hit=100 (inner 60.5)
  toothbrush export_py=133.6 cexport_run=97 empty=60 sig_hit=113 (inner 79.9)

### w4 (bench/sc1/accept/w4_gate.sh, v3.1/w4/; earlier routed-only runs: v3/w4_route.log, w4_recheck.log)
cos allowed one capture of up to 40 min (block answer 00:36). A plain w4 round takes about 22 min, so the chainer
reference is the S1 chainer stdout sha256 (3/3 S1 chainer rounds identical, same w4 file 45a0711a, same
PeTTaChainer), not fresh plain rounds. Gate per round: the full-key check HITs with a valid replay sha, and the
replayed routed file's stdout sha equals the reference with rc 0. The expanded capture must also equal the reference.
- Capture: rc 0, 1832029 ms (30.5 min), 39941 lines; expanded capture vs S1 chainer stdout: EQ.
- Replay rounds (full-key check + routed file with replayed compileadd lines): r1 rc=0 4731 ms + check 463 ms, stdout EQ vs chainer; r2 rc=0 3872 ms + check 498 ms, stdout EQ vs chainer; r3 rc=0 4303 ms + check 378 ms, stdout EQ vs chainer.
- Gate: PASS PASS PASS.
- The extra 20-answer IEEE check (accept/w4cmp2.py) does not apply here and printed route=27440 ref=20 bit_exact=0. It was written for a kernel-routed w4 that prints only the 20 answers. The replay prints the full chainer stdout, so it matched every proof line and compared the wrong pairs. The real check is the byte-equal stdout above: it equals the S1 chainer stdout, whose 20 answers S1 showed bit-exact against the kernel.
- B = this capture (1832029 ms; the S1 vm2 chainer median was 1292.5 s), E = median replay + check 4681 ms -> 391x. Cs = 9809 ms (C check cold + proofs + gen + replay build), Vs = 1832029 ms, K = 1.01.

### Acceptance items (v3.1)
| # | item | result |
|---|---|---|
| 1 | correctness | Routed files are byte-identical to the chainer, as checked by the gate (w3, existential_residual, toothbrush, and w4 against the S1 chainer stdout; all 3 rounds). Native answers, proofs ignored: 11/13 tests exactly TV-equal, and the 2 machine_failure_inversion duplicates are set-equal only (section 3). That is **not fully met**. flyingraven and stationops answers come from the chainer and are not counted. w2 equals production b100 (chainer-only, gate PASS). w4: 20/20 answers bit-exact in all 3 rounds vs the S1 kernel ref (w4_recheck.log). w4 whole-file gate PASS 3/3 vs the S1 chainer stdout sha (v3.1/w4/log.txt). |
| 2 | warm sum of medians >= 3.0x | **not met: 2.15x** (164.8 s -> 76.8 s, full-key check; v3 had 2.08x with the weaker check). Above the 2.0x stop line. The gap is the 6 gate-failing files (proof-term order, section 5), not kernel speed |
| 3 | w3 >= 10x, w4 >= 100x, none < 0.95x | w3 216.6x (85.1 s -> 0.39 s). w4: 391x, routed, gate PASS 3/3 (1832 s -> 4.68 s; B = this host's capture run; 276x against the S1 chainer median 1292.5 s). **Floor missed: stationops 0.94x**, from the separate-process check under load (section 2). Every other file is at 0.97x or above |
| 4 | cold: ledger, w2 in-process export <= 3 s, K <= 2 for w3/w4 | ledger above; w2 C export 114 ms (0014 in-process export run minus empty run), t_cc cold MISS 130 ms; w3 K = 1.01; existential_residual K = 1.02, toothbrush K = 2.33; w4 K = 1.01 |
| 5 | invalidation | 53/53 with sigcache.py --chainer (v3/invalidation_chainer.json: 50 single-atom KB edits, 1 rule edit, 1 kernel rebuild, 1 chainer source edit; 0 stale HITs, control keeps the key). The router's C check: canary_key.log 10/10 (cetta binary, chainer lib, chainer root, TV lib, deny, KB edits each give a new key; a changed replay file gives NOREPLAY) |
| 6 | partial-stream rule | standalone fixture only: 4/4 arms answer-equal to plain, mismatch refused (bench/sc1/stream/RESULTS.md). Not wired into pln-qi, which is all-or-nothing per query today |
| 7 | whole-file gate | per file in section 2. Forced-fallback fixture PASS on 3 workloads (w3, deductionrevision, smokes) only. Capture expanded == plain byte for byte in every round of every workload with a capture |
| 8 | exporter determinism | identical dag/map under PYTHONHASHSEED 0, 1, 2 and random (043e1a7, evidence/sc1-2026-12-04/do8; the reviewer reproduced it on 13 workloads) |
| - | vs PeTTa | pending: the petta-baseline task has not landed |

## 5. Re-profile: where the warm gain goes
(Numbers in this section are from the v3 run; the v3.1 re-run shows the same pattern, see section 4.)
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

