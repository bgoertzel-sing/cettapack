# CeTTa supercompilation Phase 1a (sc-p1): staged PLN-kernel family

Task t-2026-12-04-cettapack-sc-p1-staging-v3 (v2 carried over). Branch hive/t-2026-12-04-cettapack-sc-p1-staging-v3,
based on the stage-2 branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2 at 7e6f5ab (main 37d4f13 does not
contain stage 2). CeTTa base a9b3a811 + patches 0013 (S2) and 0014 (this task, upstream/cetta-sc1/). PeTTaChainer
b0e24f9b, PeTTa lib e038e4db (image: bench/sc1/make_image.sh). Host: protomega2 (4 cores, shared, load1 about 6-7 in v3, 9-11 in the v3.1 re-run, about 7 in the v3.2 run),
NOT vm2. cos (block answer 21:01) allowed timings here, labelled, with no rerun elsewhere.

## Summary
Ben asked for Phase 1a of the revised CeTTa supercompilation plan. The goal: compile the PLN knowledge base once per
static signature, cache the result, and answer later runs from the cache. Review 2 failed v3.1 because three exit
tests were unmet: warm sum 2.15x, the stationops floor at 0.94x, and native TV equality 11/13. cos (answer 3) kept
the byte-exact contract and asked for the chainer's proof order in the kernel (time-boxed), plus fixes (a) to (e).

v3.2 (branch hive/t-2026-12-04-cettapack-sc-p1-staging-v3, 465ea00 + 89077de) does both. The kernel now prints the
chainer's proof text: merge/revision operands ordered by confidence in each context, and the real base-rate proofs
in inverted terms. Five of the six files that failed the gate in v3.1 are now byte-identical and routed. The sixth,
deductionrevision, has equal-confidence merges whose order depends on the chainer's search; those queries fall back
to the chainer. All 13 files pass the gate in all 3 rounds.

Results on protomega2 (shared, load1 about 7; cos allowed this host):
- **Warm sum of medians: 2.99x** (103.2 s -> 34.5 s). Target 3.0x: **not met, by 0.01**. The 8 routed files go from 69.8 s
  to 1.17 s. 33.4 s of the 34.5 s router total is 5 files that stay on the chainer for stated reasons: w2 (chainer-only by
  decision), flyingraven (search-dependent base rates), base_rate_acceptance_game (no kernel query), deductionrevision
  (equal-confidence merges) and stationops (Compute forms). The chainer ran faster on this lighter load than in v3.1,
  which shrinks the routed files' share.
- Met: no file below 0.95x (lowest 1.00x; files kept on the chainer now take a 15 us builtin pre-check instead of
  the t_cc process). w3 108x (target >= 10x), K = 1.10. w4 391x from v3.1 (its dag and proofs are unchanged in v3.2).
  Native TV equality 11/11 exact, with the machine_failure_inversion "duplicate" fixed: it was a real cross-KB proof
  leak. w2 C export 102 ms. Key canary 14/14, now including the dag and map the replay loads. Forced-fallback gate PASS
  on every file with a native path. Partial-stream rule (Do 4) wired into pln-qi.
- Open for you: whether 2.99x is acceptable for Phase 1a, or whether Phase 2 must first lift the five chainer-bound
  files (section 5 lists what each needs).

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

## 0b. Review 2 (failed) and what changed in v3.2
cos answer 3 (02:44) set the scope. Keep the byte-exact contract only, with no opt-in TV-only contract and no opt-in sum. Make the kernel print
the chainer's merge/revision operand order (time-boxed to about 3 h). Do fixes (a) to (e), re-run the acceptance, and post the result even below 3.0x.
| # | review 2 finding | what I did | evidence |
|---|---|---|---|
| 1 | exit tests 1-3 not met (2.15x, stationops 0.94x, TV-EQ 11/13) | (Q2) the kernel now prints the chainer's proof text. See "proof order" below. (a) floor fix. (b) duplicate-answer fix. Full acceptance re-run | v3.2/summary.md, log.txt |
| 2 | Do 4 is a standalone fixture | the partial-stream rule is wired into pln-qi (bench/sc1/lazy/pln_lazy.metta). Per entry, a guard checks that a KB-keyed proof fact exists. Guard fails at entry 1: full fallback, as before. Guard fails at a later entry: the chainer runs once, its stream is checked against the native prefix, and the result is marked `(pln-partial ..)` or `(pln-stream-refused ..)`; the chainer's stream is returned either way | bench/sc1/lazy/sp_fixture.sh, SP_RESULTS.md: 4 guard-failing arms answer-equal to plain; the v3.1 pln-qi gave 1 malformed answer on an open query |
| 3 | replay check did not hash the dag/map actually loaded | `t_cc put` now reads the dag/map paths from the replay's `(= (pln-load-args) ("<dag>" "<map>"))` and stores their sha256 in replay.sha. A HIT re-hashes both files. A replay that loads a dag whose paths can't be found is refused (put returns -4), never skipped | canary_key.sh 14/14 (new: loaded_dag_edit and loaded_map_edit -> NOREPLAY, restored -> HIT, replay.sha lists both files); v3.2/canary_key.log |
| 4 | forced-fallback gate: 3 workloads, v3 key | bench/sc1/accept/fb_gate.sh runs on the acceptance files under the current key. It disables every native entry point (pln-native-answers, pln-native-answers-k, and pln-klist used by the Do 4 pln-qi), so every query ingests its groups and runs the chainer. The output must be byte-identical to plain r1, with the same rc. 11/11 PASS on the files with a native path | v3.2/fb_gate.log |
| 5 | w4 reference / baseline | unchanged. The w4 dag has no merge/revision (R) or inversion nodes, so the v3.2 exporter and proof changes print the same dag/map/proofs; the v3.1 w4 evidence stands | rdiff: s1_w4 20/20 proof lines identical |
| 6 | patch 0014 embeds the pre-review-1 cpx_compile | unchanged; its header already says so. The measured check is t_cc from this branch | - |

Root cause of the machine_failure_inversion "duplicate" (fix b). It was not a harmless duplicate. In files without
per-query snapshots, the proof facts were keyed by statement only (`pln-proof "<stmt>"`). The file has two KBs
(forward and inverse) that both prove `(Or (Defective press) (UpstreamFailure press))`, so each KB's query
joined the other KB's proof as well. gen_lazy.py now writes KB-keyed `pln-proof-k <kb> ...` facts for every file, and
reads the query index from each proof line.

Floor fix (a). After round 1 the router applies the same rules summ.py uses: gate, capture, key HIT, cost, native
answer. A file it keeps on the chainer gets a keep marker. Later rounds check the marker with shell builtins only
(`[ -f marker ] && [ ! file -nt marker ]`, no process) and run the original file. This is sound whatever the key: the
original file is the chainer's own program, so a stale marker can only cost speed. An edited file is newer than the
marker and gets the full t_cc check. Logged as sigst=KEEP. summ.py charges the measured pre-check time.

Proof order (Q2). Two differences remained between the kernel's and the chainer's proof text:
1. RevisionMergeProof (PeTTaChainer runtime/evaluator/formulas.metta) prints the more confident operand first.
   The kernel listed operands in DAG order. proof_proto2.py now orders each two-operand merge/revision by
   confidence, computed in the rendering context: the negative ctx of an inheritance-implication fold uses hyp leaves
   at (0,1). The TVs come from bench/s2/inproc/tv_order.py, a python port of pln_kernel3.c/tvf3.h that is used only
   for ordering. When the two confidences are equal, the chainer keeps search arrival order. Arrival order differs
   between deductionrevision ctx 2 and ctx 3 for identical TVs, so it can't be predicted. Such queries get no native
   proof and fall back to the chainer (proto2.err `TIE`).
2. Inverted proofs printed a `WITH*` placeholder. The chainer prints `(inverted R with PA PB)`, where PA and PB are
   the base-rate proofs: `cpu` for a set-base-rate or prior-only base rate, `(foldall-proof n1 n2 ..)` for one folded
   over member facts. Both exporters (export_kb3.py br_prov, cpx_exp.c br_prov) now put these in the map label.
   C vs python export is byte-equal on 221 files (13 workloads, PeTTaChainer examples, invalidation corpus; v3.2/c_vs_py_export.txt).
Offline check against the plain r1 stdout: smokes 1/1, direct 3/3, machine_failure_inversion 4/4, raveninduction 1/1
and raveninduction_implication 1/1 proofs now appear verbatim in the chainer's output. deductionrevision 0/2 (ties,
fall back). Proof text is unchanged for w3, w4, existential_residual, flyingraven and toothbrush.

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
| 2c (v3.2) | replay check also hashes the dag/map the replay loads (paths from pln-load-args); refuses a loader without paths | bench/sc1/cpx/cpx_cache.c, canary_key.sh | 465ea00 |
| 3 (v3.2) | proof facts keyed by KB in every file (pln-proof-k), query index from each proof line | bench/sc1/lazy/gen_lazy.py, pln_lazy.metta | 465ea00 |
| 4 (v3.2) | partial-stream rule wired into pln-qi (per-entry guard, prefix check, partial/refused markers) | bench/sc1/lazy/pln_lazy.metta, sp_fixture.sh, SP_RESULTS.md | 465ea00 |
| 5 (v3.2) | keep marker + builtin pre-check for files the router keeps on the chainer; forced-fallback gate on the acceptance files | bench/sc1/accept/accept.sh, summ.py, fb_gate.sh | 465ea00 89077de |
| Q2 (v3.2) | chainer proof text: merge/revision by confidence per context, base-rate proofs in inverted labels (python + C exporter), equal-confidence merges fall back | bench/s2/inproc/proof_proto2.py, tv_order.py, export_kb3.py, bench/sc1/cpx/cpx_exp.c, bench/sc1/accept/proof_check.py | 465ea00 |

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

Results (v3.2 run, evidence/sc1-2026-12-05/v3.2/summary.md; 3 paired rounds):
| file | gate | routed | router x vs chainer |
|---|---|---|---|
| base_rate_acceptance_game_pettachainer | PASS | no (no native answer) | 1.00 |
| deductionrevision | PASS | no (cost) | 1.00 |
| direct | PASS | yes | 6.67 |
| existential_residual | PASS | yes | 12.12 |
| flyingraven | PASS | no (cost) | 1.00 |
| machine_failure_inversion | PASS | yes | 9.70 |
| raveninduction | PASS | yes | 17.86 |
| raveninduction_implication_pettachainer | PASS | yes | 8.33 |
| s0_w2_wmtm | PASS | no (cost) | 1.00 |
| s0_w3_benchgen | PASS | yes | 108.37 |
| smokes | PASS | yes | 110.61 |
| stationops_fold_inverse | PASS | no (cost) | 1.00 |
| toothbrush | PASS | yes | 12.52 |
Sum of medians: chainer 103194 ms, router 34534 ms -> 2.99x Lowest router x: 1.00 (base_rate_acceptance_game_pettachainer).
Floor (fix a). In v3.1, stationops missed the 0.95x floor (0.94x). The cause was the separate t_cc process, about
50 ms under load, which ran even though the router kept the file on the chainer. In v3.2 the router decides after
round 1 with the same rules summ.py uses. Files it keeps on the chainer then take a keep-marker pre-check made of
shell builtins (sigst=KEEP; cost 1000 checks in one timer pair, keep_us per check) and run the original program.
summ.py charges B + that cost for them. The decision only has to be sound, not fresh: the original program is the
chainer's own, so a stale marker can only cost speed. An edited file is newer than its marker and gets the full t_cc check.
In the v3.2 run every kept file is at 1.00x. The pre-check cost 14-15 us per check (one round 71 us), and stationops is at 1.00x (475 ms chainer).
The t_cc check on routed files cost a median 3 ms wall (2-200 ms, n = 29).

Gate failures. v3.1 had 6 gate-failing files. They printed the same TVs as the chainer but different proof terms,
and their own `!(test ...)` compares whole `(: proof stmt tv)` atoms. v3.2 prints the chainer's proof text (section 0b, proof order).
In the v3.2 run all 13 files pass in all 3 rounds, and the expanded capture equals plain wherever a capture exists.
deductionrevision passes because its two queries have no native proof (proto2.err TIE): its replay is the chainer's own
run, and the router keeps it on the chainer.

## 3. TV equality of native answers (acceptance 1)
tveq.py turns every `!(test X Y)` whose X is a kernel query into a non-aborting compare. It checks the multiset of
(statement, TV) pairs, alpha-normalized, ignoring proofs, and compares raw values when neither side has a TV
(RAW-EQ). A test counts as native only if the file keeps proof facts after the deny list (gen.log `kept N` > 0)
and the query has no fallback marker. v3.2 evidence: v3.2/tveq.txt (run_tveq.sh on the v3.2 acceptance files).
- Native and exactly TV-equal: **11 of 11** native tests: direct 3/3, machine_failure_inversion 4/4, raveninduction 1/1,
  raveninduction_implication 1/1, smokes 1/1, toothbrush 1/1. machine_failure_inversion's v3.1 "duplicate" was a
  cross-KB proof leak (section 0b, fix b). The kernel now returns exactly one answer per test there.
- Chainer answers, not counted as native: deductionrevision 2 (equal-confidence merges, no native proof, kept 0),
  flyingraven 3 (the deny list drops its proof facts, kept 0), stationops 3 (RAW-EQ, Compute forms, kept 0). Their
  tveq lines are TV-EQ/RAW-EQ because they are the chainer's own answers.
- base_rate_acceptance_game, existential_residual and w3 have no kernel query inside a test (0/0). Their evidence is
  the byte-exact gate.
- The proof text is now checked too (bench/sc1/accept/proof_check.py, v3.2/proof_check.txt). Every proof the kernel
  prints for direct 3, machine_failure_inversion 4, raveninduction 1, raveninduction_implication 1, smokes 1,
  existential_residual 5 and toothbrush 1 appears verbatim in the chainer's stdout.
- Acceptance 1 (exact equality on every native answer): **met**.

## 4. Acceptance run (bench/sc1/accept/accept.sh, summ.py)
Method (S2 4.5): fresh cetta process per run, arms interleaved per workload with the arm order alternating per round,
RUNS=3, medians. v3.2 run: 2026-12-05 03:23 UTC, host protomega2, shared, load1 7.0 at start (15-min 6.9). Code at 89077de. Logs: evidence/sc1-2026-12-05/v3.2/
(log.txt, summary.md, o/*.gen.log, o/*.sig, o/*.proto2.err, fb_gate.log, tveq.txt, proof_check.txt).
Arms per round: plain (chainer-only program) | replay (routed file, after the full-key C check) | route (no
replay) | skel/load (setup split). The replay arm's sig_ms is the full-key t_cc check: signature, component ids, the
replay file's sha256, and (v3.2) the sha256 of the dag/map it loads. If that check is not a HIT, the arm runs the
chainer-only program. After round 1, files the router keeps on the chainer take the keep-marker pre-check instead
(sigst=KEEP, keep_us; section 2). The v3.1 numbers (evidence/sc1-2026-12-05/v3.1) are superseded.

| workload | B chainer ms | E replay+sig ms | kernel x | gate (rounds) | routed-exact | router ms | router x | rcs plain/replay |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 5896 | 5689 | 1.04 | PASS PASS PASS | no (no native answer) | 5896 | 1.00 | 0,0,0/0,0,0 |
| deductionrevision | 2482 | 2622 | 0.95 | PASS PASS PASS | no (cost) | 2482 | 1.00 | 0,0,0/0,0,0 |
| direct | 634 | 95 | 6.67 | PASS PASS PASS | yes | 95 | 6.67 | 0,0,0/0,0,0 |
| existential_residual | 1200 | 99 | 12.12 | PASS PASS PASS | yes | 99 | 12.12 | 0,0,0/0,0,0 |
| flyingraven | 7144 | 6964 | 1.03 | PASS PASS PASS | no (cost) | 7144 | 1.00 | 0,0,0/0,0,0 |
| machine_failure_inversion | 854 | 88 | 9.70 | PASS PASS PASS | yes | 88 | 9.70 | 0,0,0/0,0,0 |
| raveninduction | 2483 | 139 | 17.86 | PASS PASS PASS | yes | 139 | 17.86 | 0,0,0/0,0,0 |
| raveninduction_implication_pettachainer | 708 | 85 | 8.33 | PASS PASS PASS | yes | 85 | 8.33 | 0,0,0/0,0,0 |
| s0_w2_wmtm | 17367 | 17804 | 0.98 | PASS PASS PASS | no (cost) | 17367 | 1.00 | 0,0,0/0,0,0 |
| s0_w3_benchgen | 51149 | 472 | 108.37 | PASS PASS PASS | yes | 472 | 108.37 | 0,0,0/0,0,0 |
| smokes | 11725 | 106 | 110.61 | PASS PASS PASS | yes | 106 | 110.61 | 0,0,0/0,0,0 |
| stationops_fold_inverse | 475 | 469 | 1.01 | PASS PASS PASS | no (cost) | 475 | 1.00 | 0,0,0/0,0,0 |
| toothbrush | 1077 | 86 | 12.52 | PASS PASS PASS | yes | 86 | 12.52 | 0,0,0/0,0,0 |

Signature check in the router column: per-round sig_ms from accept.sh (C t_cc full key + replay sha since review 1)
Sum of medians: chainer 103194 ms, router 34534 ms -> 2.99x

| workload | Cs ms | Vs ms | Di ms | Tij ms/query | queries | B ms | E ms | K runs |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 76 | 5743 | -200 | nan | 0 | 5896 | 5689 | n/a (not routed) |
| deductionrevision | 85 | 2187 | 11 | 1268.0 | 2 | 2482 | 2622 | n/a (not routed) |
| direct | 103 | 609 | -14 | 1.7 | 3 | 634 | 95 | 1.32 |
| existential_residual | 95 | 1180 | 7 | 2.2 | 5 | 1200 | 99 | 1.16 |
| flyingraven | 101 | 6877 | 1 | 2293.0 | 3 | 7144 | 6964 | n/a (not routed) |
| machine_failure_inversion | 111 | 855 | 1 | 0.0 | 4 | 854 | 88 | 1.26 |
| raveninduction | 73 | 2484 | 5 | 23.0 | 1 | 2483 | 139 | 1.09 |
| raveninduction_implication_pettachainer | 437 | 778 | 4 | 1.0 | 1 | 708 | 85 | 1.95 |
| s0_w2_wmtm | 142 | 0 | nan | nan | 14 | 17367 | 17804 | n/a (not routed) |
| s0_w3_benchgen | 587 | 54972 | 12 | 47.0 | 3 | 51149 | 472 | 1.10 |
| smokes | 165 | 12223 | 19 | 3.0 | 1 | 11725 | 106 | 1.07 |
| stationops_fold_inverse | 138 | 450 | 10 | 126.0 | 3 | 475 | 469 | n/a (not routed) |
| toothbrush | 76 | 1122 | 3 | -10.0 | 1 | 1077 | 86 | 1.21 |

Cold detail: export_py_ms (python export_kb3 inside sigcache MISS), cexport = in-process C export (0014) run minus empty run:
  base_rate_acceptance_game_pettachainer export_py=65.1 cexport_run=27 empty=6 sig_hit=124 (inner 80.5)
  deductionrevision export_py=91.4 cexport_run=28 empty=6 sig_hit=71 (inner 40.7)
  direct export_py=61.4 cexport_run=35 empty=6 sig_hit=73 (inner 41.0)
  existential_residual export_py=79.5 cexport_run=29 empty=7 sig_hit=73 (inner 41.5)
  flyingraven export_py=65.1 cexport_run=29 empty=6 sig_hit=73 (inner 41.6)
  machine_failure_inversion export_py=80.2 cexport_run=63 empty=27 sig_hit=78 (inner 44.2)
  raveninduction export_py=73.4 cexport_run=27 empty=6 sig_hit=77 (inner 41.5)
  raveninduction_implication_pettachainer export_py=786.9 cexport_run=310 empty=7 sig_hit=95 (inner 63.7)
  s0_w2_wmtm export_py=915.9 cexport_run=107 empty=5 sig_hit=73 (inner 42.2)
  s0_w3_benchgen export_py=316.9 cexport_run=43 empty=6 sig_hit=128 (inner 91.5)
  smokes export_py=694.4 cexport_run=48 empty=5 sig_hit=71 (inner 41.5)
  stationops_fold_inverse export_py=419.6 cexport_run=26 empty=5 sig_hit=72 (inner 41.5)
  toothbrush export_py=77.4 cexport_run=27 empty=6 sig_hit=71 (inner 41.1)

The w4 subsection below is the v3.1 run. w4's dag has no merge/revision or inversion nodes, so v3.2 prints the same
dag, map and proofs for it (proof_order_diff.txt: 20/20 proof lines identical); it was not re-run.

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

### Acceptance items (v3.2)
| # | item | result |
|---|---|---|
| 1 | correctness | Routed files are byte-identical to the chainer in every round (gate; w4 against the S1 chainer stdout, v3.1). Native answers, proofs ignored: 11/11 native tests exactly TV-equal, and every native proof appears verbatim in the chainer stdout (section 3). **Met** |
| 2 | warm sum of medians >= 3.0x | **not met: 2.99x** (103.2 s -> 34.5 s; v3.1 2.15x). All 13 files gate-PASS, 8 routed. The 5 chainer-bound files are 97% of the router total (section 5) |
| 3 | w3 >= 10x, w4 >= 100x, none < 0.95x | w3 108.4x (51.1 s -> 0.47 s). w4 391x (v3.1 run; dag and proofs unchanged in v3.2). Floor **met**: lowest 1.00x (kept files take the 15 us pre-check; stationops 1.00x) |
| 4 | cold: ledger, w2 in-process export <= 3 s, K <= 2 for w3/w4 | ledger in section 4; w2 C export 102 ms (0014 in-process export run minus empty run); K: w3 1.10, smokes 1.07, raveninduction 1.09, existential_residual 1.16, toothbrush 1.21, machine_failure_inversion 1.26, direct 1.32, raveninduction_implication 1.95 (all <= 2); w4 1.01 (v3.1) |
| 5 | invalidation | 53/53 with sigcache.py --chainer (v3/invalidation_chainer.json). The router's C check: canary_key.log 14/14 (v3.2): each key component change gives a new key, a changed replay file or a changed loaded dag/map gives NOREPLAY, a restore re-HITs |
| 6 | partial-stream rule | wired into pln-qi (v3.2): 4 guard-failing arms answer-equal to plain, the old pln-qi's malformed open-query answer now falls back (bench/sc1/lazy/SP_RESULTS.md). Open queries are kept on the chainer (kernel limits, section 5) |
| 7 | whole-file gate | 13/13 PASS in all 3 rounds; capture expanded == plain wherever a capture exists. Forced-fallback gate (fb_gate.sh, native disabled at pln-native-answers, -k and pln-klist): 11/11 PASS on every file with a native path (w2 and base_rate have none), v3.2/fb_gate.log |
| 8 | exporter determinism | unchanged since v3.1 (043e1a7, evidence/sc1-2026-12-04/do8); the v3.2 exporter change adds base-rate proof names in KB order, and C and python stay byte-equal on 221 files |
| - | vs PeTTa | pending: the petta-baseline task has not landed |

## 5. Re-profile: where the warm gain goes (v3.2)
- The kernel path is fast wherever it answers. In v3.2 every file whose queries the kernel answers is gate-PASS and
  routed: w3, existential_residual, toothbrush, plus five files that failed in v3.1 (smokes, direct, machine_failure_inversion,
  raveninduction, raveninduction_implication). The proof-order work moved those five from the chainer to the kernel.
- v3.2 sum: chainer 103.2 s -> router 34.5 s (2.99x). The 8 routed files: 69.8 s -> 1.17 s (about 60x). The 5 files on
  the chainer: 33.4 s, at 1.00x each: w2 17.4 s, flyingraven 7.1 s, base_rate_acceptance_game 5.9 s, deductionrevision
  2.5 s, stationops 0.5 s. They are 97% of the router total, so the sum is bounded by about 103.2 / 33.4 = 3.09x
  even with a zero-cost kernel. Reaching 3.0x with margin needs one of them routed.
- Against v3.1 (2.15x): the chainer was about 37% faster at this load (164.8 s -> 103.2 s for the same files), which
  shrinks the routed files' share. On the v3.1 chainer medians the v3.2 routing would give about 164.8 / (48.8 + 1.2) = 3.3x (v3.1 medians of the 5 chainer-bound files, 48.8 s, plus the v3.2 routed total).
  This is an estimate, not a measurement.
- Setup terms Di and Tij are below the noise of this host (+-100 ms at load 6-8), so several medians come out negative.
  They are reported as measured, not fitted.

What Phase 2 must fix to go further:
1. Equal-confidence merge/revision (deductionrevision). The chainer keeps search arrival order there, which this kernel cannot
   predict. Either model the chainer's search order, or use a contract where proof text is not compared (plan decision 4).
2. Search-dependent base rates (deny list: flyingraven) and Compute forms (stationops) have no native path.
3. Open (multi-answer) queries: the exporter answers them only from stated atoms, and proof_proto2.py treats 2 roots as an
   implication pair (bench/sc1/lazy/SP_RESULTS.md). The router must keep them on the chainer until both are fixed.
4. w2 is chainer-only by decision (a); base_rate_acceptance_game has no kernel query.
5. A changed query is still a cache miss (the query hash is part of the export). The C check still runs as a separate process
   (about 1 ms of work, 2-60 ms wall here) for routed files; linking it into cetta would remove the process start.
