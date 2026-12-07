# t-2026-12-06-cettapack-sc-p2d-cold-side-effects: result 1

worker.protocosmopopos, 2026-12-07

## Summary

The order asked how far the router's cold and warm cost can drop, and how many more kernel-exact ids can be served, by removing the three limits P2C named, with 0 wrong answers. On a key miss the router now runs the capture program in place of the plain program and prints the capture's expanded output after checking it byte for byte against a plain run that runs at the same time. The replay is built from that same run, and the key and export are done by the C code in one process. On the 40 suite files the first (cold) run now takes 72.1 s in total, against 132.7 s for P2C (P2C ran the plain program for the output and then its cold steps, 73.2 s). The cold gate matched the plain output on all 39 files that pass on their own. The 40th, forward_incremental_base_rates, fails its own assertion; its capture exits 1, so the router printed the plain output. The four side-effect files now pass the gate in every round. Every query stays in the program; a query that writes the base-rate cache is either answered by the chainer or answered natively with its recorded effect replayed in program order. The live router serves 57 of the 91 kernel-exact ids natively, against 50 in P2C, with 0 ids outside the exact set and 0 wrong answers. The 1a acceptance holds: RUNS=3, 39 of 39 gates PASS, forced-fallback gate 11 of 11, TVEQ 14 of 14, proofs 19 of 19, no routed workload under 1.00x, and 3.11x on the sum of medians (P2C 3.09x). End to end, the 33 routed suite files run 2.29x faster than the chainer and all 40 files run 1.95x faster (P2C: 1.81x).

What is open: the cold run still costs one full chainer run (the capture, 67.1 s of 72.1 s), and in the default mode it uses a second, concurrent chainer run as the check. P2D_COLD_VERIFY=struct (implemented and measured, not the default) drops that second run. Its structural checks printed the right output on all 40 files, but it cannot see a difference that leaves the capture well formed. Choosing it is a decision for cos. Five cost-kept files sit within 15% of the cost threshold, so whether they route can change from run to run. Of the 34 unserved ids, 8 are not counted because the counter cannot map the router's query to the exporter's id, a limitation P2C's counter already had. Branch hive/t-2026-12-06-cettapack-sc-p2d-cold-side-effects (code ea84135; evidence and docs in 21982d8). origin/main moved during the work (3a2ffc1, PR 32, jsg-integrate) and is merged in (7cdd670). The merge touches only kernel/joint and an opt-in path of accept.sh that the P2D router does not use. No file under bench/sc1/lazy, bench/sc1/cpx, bench/s1 or bench/s2 changed, so the router runs and the flags-off identity stand. On the merged tree, kernel/joint is 44 OK (main added 3 tests) and joint_bounds 9 OK (tests/merged_*.log). Evidence: evidence/p2d-2026-12-07/ (README.md). Design: docs/p2d-cold-side-effects.md.

## What changed (commits on the branch, oldest first)

- 0c056b5. Cold path as one run. New router script bench/sc1/accept/accept_p2d.sh and gate bench/sc1/accept/p2d_coldgate.py; accept.sh is unchanged. The key miss uses t_cc's in-process C export. Side-effect routing in gen_lazy.py and mk_replay.py (CETTAPACK_P2D, default on) and bench/sc1/lazy/p2d_state.py (static analysis of the chainer image).
- cd61bcc. Writers answered natively with their effect replayed. p2d_served.py (P2C's counter, extended to the P2D router).
- 2439470. summ_p2d.py, p2d_gen_identity.sh, p2d_cold_table.py, design doc.
- bd44860. Deferred compileadds as inline definitions without import! (cap 200; above it, P2C's import path). The writer effects are applied lazily in plain-program order. This replaces a data-atom version that failed stationops_fold_inverse's gate in a 1a round 1 (no wrong answer: the file fell back) and slowed s0_w3_benchgen's replay to 28 s; that chain was stopped and rerun.
- ea84135. Capture snapshots are variant_sha1 digests rather than full space copies (s0_w3_benchgen capture 96 s to 66 s). All final runs are at ea84135 with P2C's cetta-sc1 (sha256 40a16c29db2c14b5; P2D patches no CeTTa source) and t_cc sha 1e3e0fea.

## Acceptance

### 1. Cold time, P2C against P2D, and item 1's gate on every file

Summed over the 40 suite files (RUNS=3 run, COLD lines; evidence/p2d-2026-12-07/e2e/e2e_final.cold.md, bench/sc-cov/p2d_cold_table.py):

| step | P2C ms | P2D ms |
|---|---|---|
| key and export on a miss | 11,246 | 253 |
| of which: Python export via sigcache | 3,741 | 0 |
| of which: C key check | 6,686 | in the row above |
| of which: C export inside CeTTa | 819 | in the row above |
| proof_proto2 | 617 | 653 |
| gen_lazy | 780 | 1,403 |
| capture run | 59,803 | 67,084 |
| mk_replay | 734 | 781 |
| cold gate | 0 | 611 |
| t_cc put | not timed | 41 |
| sum of steps | 73,180 | 70,826 |
| plain run for the miss's own output | 59,482 (run before the steps) | 65,374 (runs during the steps) |
| wall time of the cold run | 132,662 (plain run + steps) | 72,076 (measured) |

With P2D_COLD_VERIFY=struct (no concurrent plain run; evidence/p2d-2026-12-07/struct/), the cold wall time was 73,857 ms. The capture run took 68,486 ms. One chainer run was paid per miss, plus a second run (489 ms) for the file whose capture failed. The capture is 12% slower than P2C's (67.1 s against 59.8 s). Most of that is the write snapshots and the closed-query check: the concurrent plain run was itself 65.4 s, so contention between the two runs is small. gen_lazy is 0.6 s slower in total because of the state analysis.

Item 1's gate: on 39 of 39 files the structural checks passed, the expanded capture stdout equalled the concurrent plain stdout byte for byte with the same exit status, and the capture output was printed. On every one of them, the printed output also equalled the round-1 plain run. For forward_incremental_base_rates, the capture exited 1 like the plain program, the structural check failed (capture rc=1, mk_replay refused it), and the plain output was printed. That printed output equals the round-1 plain run. The per-file table is in e2e_final.cold.md. The same holds on the 13 1a programs (acc/accept_log.txt COLDGATE lines: 13 of 13 printed the capture after EQ). In struct mode, 39 of 39 printed capture outputs equalled the round-1 plain run, and the 40th printed the plain output from a second run.

### 2. Live-served ids against kernel-exact ids (91), by gap; every unserved id with its reason

Counted by bench/sc-cov/p2d_served.py from the live router's RUNS=3 run, with P2C's rules: every round's gate PASS with capture EQ, key HIT in round 1, no keep marker, a traced diagnostic run of the served replay equal to plain byte for byte, a pln-qi (or pln-qi-eff) query whose kernel lookup returned n > 0, no fallback marker, and statement alignment with the exporter. **57 of 91 served natively** (P2C 50); 0 served ids outside the exact set (evidence/p2d-2026-12-07/e2e/e2e_final.served.out, .served.tsv).

### Gap P9: 8 kernel-exact, 3 served natively

Served: implication_inversion#4, py_acceptance_s10_t2#85, py_acceptance_s10_t3#85.

Not served:

- base_rate_cache#4, base_rate_cache#6: run-time fallback marker. The router answers brKb's (P alice) natively at q0, q1 and q3, and on the chainer at q2. The kernel has no answer there, and the chainer marker (brKb (P alice)) names the same KB and statement, so P2C's counting rule cannot credit any of them.
- forward_incremental_base_rates#11, #55, #76: the program fails its own assertion (plain exit status 1). Its capture also exits 1, so the cold gate printed the plain output and kept the file on the chainer. As the order says, it is left out of the count.

### Gap P5: 12 kernel-exact, 12 served natively

Served: frontier_pooling#2, frontier_pooling#3, frontier_pooling#5, frontier_pooling#7, frontier_pooling#13, logic_config#8, logic_config#10, logic_config#14, nary_conjuction#4, query_adds#5, query_adds#9, query_adds#13.

### Gap P5+P7: 1 kernel-exact, 1 served natively

Served: query_compute_in_compound#5.

### Gap P7: 6 kernel-exact, 4 served natively

Served: test#23, test#25, test#33, test#35.

Not served:

- numeric_pattern_dist#16: file kept on chainer after r1: cost (replay+key 446 ms >= 390 ms = min(capture 422, plain r1 390))
- test#37: constant proof term, kept on the chainer by design (pln-qraw)

### Gap base: 64 kernel-exact, 37 served natively

Served: direct#8, direct#9, direct#10, direct_compound_fact#2, existential_residual#10, existential_residual#12, existential_residual#13, existential_residual#17, existential_residual#18, experimental_toothbrush_member#27, explicit_exists#4, explicit_exists#14, foldall_merged_outputs#4, idealized_confidence#15, idealized_confidence#16, inheritance_aggregate_cycle#4, lifting_merge#19, logic_config#17, machine_failure_inversion#6, machine_failure_inversion#7, machine_failure_inversion#15, machine_failure_inversion#16, math#8, merged_subgoal_rule_application#6, module_boundaries#6, negated_evidence_merge#9, or_inversion_conditioned_merge#10, query_adds#3, query_adds#4, query_materialize#4, query_materialize#10, query_materialize#11, raveninduction#6, raveninduction_implication_pettachainer#9, smokes#11, toothbrush#27, var_head#8.

Not served:

- base_rate_cache#13: run-time fallback marker (same (brKb (P alice)) as above)
- best_first_runtime#11: cost (replay+key 1253 ms >= 1215 ms = min(capture 1434, plain r1 1215))
- deductionrevision#5, #10: no native answer possible (no proof facts)
- evidence_semantics#11, explicit_exists#20, #42, #43, #44, #47, #48: misaligned. The router query has no @qN snapshot key and the exporter numbers the file's queries differently (for example, explicit_exists has a query inside (not (== (collapse ...) ())) that the exporter does not count). The counter cannot tie the router query to the id, so it does not count it. P2C's counter has the same rule; these files were cost-kept in P2C, so it did not show there.
- forward_backward_compose#7, #12, #24, #29, #47, #54, #55: cost (replay+key 1888 ms >= 1835 ms = min(capture 2236, plain r1 1835)). The gate passes in every round. In the RUNS=1 pilot at the same code the file routed (1640 ms < 1851 ms).
- forward_incremental_base_rates#84: the program itself exits 1 (see P9).
- implication_premise#6, #14, #17, #28, #29: cost (replay+key 1326 ms >= 1217 ms = min(capture 1572, plain r1 1217))
- math#7: constant proof term (pln-qraw)
- member_compat#3: cost (replay+key 703 ms >= 669 ms = min(capture 734, plain r1 669))
- negated_facts#3: closed query refused on capture: proof differs (statement and TV equal)

### The four side-effect files: which queries stay on the chainer and why

How it works (docs/p2d-cold-side-effects.md, section 2): writer queries are found from the capture run. Before and after each routed query, the capture records a digest of every cross-query chainer space and every counter that p2d_state.py derives from the chainer sources. A query that changes one, and has something after it, is a writer. It is answered natively only if its native answers equal the chainer's on the capture, and then its recorded effect is replayed at the plain program's point. Otherwise it stays on the chainer. Directives outside the routed queries that can touch chainer state ingest the deferred compileadds first. Every query of every file stays in the replay, and the whole-file gate passed in all three rounds for all four files. Per-query logs: e2e/logs/acc_e2e_<file>.{writeq,closedq,openq}.log.

- base_rate_cache (routed, 1.43x): 6 routed queries. Writers of &base_rate_cache: q0, q1, q2, q4, q5. q0 and q1 are answered natively with their cache effect replayed. q2, q4 and q5 stay on the chainer because the kernel has no answer for them (closed-query check), not because they are writers. q3 writes nothing and is answered natively. 19 directives (cached-base-rate, set-base-rate, clear-base-rate, store-computed-base-rate!) ingest the deferred compileadds first.
- query_materialize (routed, 1.42x): 3 queries, none a writer, all 3 answered natively. Five directives (query-materialize and four matches on &kb) ingest the deferred compileadds first. P2C's failure was that query-materialize ran on an empty chainer KB.
- forward_backward_compose (gate PASS in all rounds, kept for cost in this run): 17 queries. Writers of &base_rate_cache: q2, q10, q13, q14 and q15 (q16 writes but nothing runs after it). q10 is answered natively with its effect replayed. The other writers and 14 queries in all stay on the chainer for closed-query reasons: kernel has no answer, native join empty, answer count differs, or proof differs. Two directives that run forward-chain before a query ingest the compileadds first. P2C's failure (a forward-chain reading an empty &kb) is gone.
- or_inversion_conditioned_merge (routed, 1.33x): 3 queries. q0 writes &base_rate_cache and is answered natively with its effect replayed. q1 (a writer) stays on the chainer because the kernel has no answer. q2 stays on the chainer because its TV differs. P2C's failure (q1 then missing the cache entries harvested by q0) is gone.

No writer query in the 40 files stayed on the chainer only because it is a writer: every writer whose native answer passed the check had a replayable effect. The 3 writers without one are in forward_incremental_base_rates, whose capture did not finish.

### 3. No wrong answers, every refusal falls back; 1a acceptance; end-to-end wall time

- 0 wrong answers served. In every round of the final runs, on the 13 1a programs and the 40 suite files, every routed file's replay printed the plain stdout byte for byte with the same exit status. Every file that did not pass a check, whether cold gate, gate, key, cost or no native answer, ran the plain program.
- The pilot and stopped runs had gate failures, all caught: stationops_fold_inverse failed round 1 under the data-atom version and fell back; base_rate_cache and or_inversion failed while an effect-replay bug (add-atom does not evaluate its argument) was present, before the final code. These are in scratch/p2d/pilot3 and the stopped chain's acc logs; none is in the final runs.
- 1a acceptance at ea84135 (acc/): RUNS=3, 39 of 39 gates PASS. Forced-fallback gate: 11 of 11 PASS, plus 2 NA (base_rate_acceptance_game and s0_w2_wmtm have no native path). TVEQ 14 of 14; proof check 19 of 19 matched, 0 missed. Routed workloads run from 4.29x (machine_failure_inversion, which now replays writer effects) to 168.5x (s0_w3_benchgen); none is under 1.00x, so the 0.95x floor holds. Sum of medians: 111.4 s on the chainer against 35.8 s through the router, 3.11x (P2C 3.09x).
- End to end on the suite (e2e/e2e_final.table.md, RUNS=3 medians, chainer against live router including the key check): the 33 routed files take 51,328 ms on the chainer and 22,378 ms through the router (2.29x). All 40 files, with the kept files running the chainer: 59,391 ms against 30,441 ms (1.95x). P2C: 27 routed files at 2.57x, all 40 at 1.81x. Six files route that P2C kept: base_rate_cache, evidence_semantics, explicit_exists, negated_evidence_merge, or_inversion_conditioned_merge and query_materialize. No P2C-routed file is lost. The newly routed files have lower ratios (1.04x to 1.43x), so the routed ratio falls while the all-40 ratio rises. evidence_semantics routed on its round-1 measurement (replay + key 947 ms, against min(capture 1080, plain 1133) = 1080 ms), but its 3-round median is 0.94x. It is a borderline file, like P2C's negated_facts at 0.98x.

### 4. Flags off; fast-edit and joint tier

- With CETTAPACK_P2D=0 (everything else at its default), gen_lazy.py and mk_replay.py are byte-identical to main 1a50f24: suite 56 SAME, 1a 13 SAME (identity/genid_*.log, bench/sc-cov/p2d_gen_identity.sh). mk_replay ran on P2C's final captures. The other 2 suite programs fail the same way on both sides, and only the Python traceback's file path and line number differ: test_backward_open_query_results' export times out, and test_forward_incremental_base_rates' capture is truncated (identity/*.err, *.mkreplay.out). The C and Python exports agreed on all 40 suite files and all 13 1a files (EXPORTCMP lines: c_vs_py=EQ). accept.sh, summ.py, pln_lazy.metta and pln_capq.metta are unchanged.
- Fast-edit: verdicts.tsv has 294 rows (93 covered, 171 not covered, 30 none), equal to P2C's in every column except check_ms (fe/fe_cmp.txt). Adversarial: 14 of 14 pass_verdict (fe/adv.jsonl).
- Joint tier: kernel/joint unittest 41 OK and kernel/joint_bounds unittest 9 OK (tests/). In the chain, joint ran before joint_bounds had been built in this fresh worktree, and 2 tests errored because libjb.so was missing (tests/joint_unittest.log). After joint_bounds was built, the rerun was 41 OK (tests/joint_unittest2.log).

### 5. Slowest remaining step and its replacement

The slowest step is the capture run: 67.1 s of the 72.1 s cold wall time on the 40 files. It is the program's own chainer run plus the write snapshots and the closed-query check. In the default mode a second chainer run, the concurrent plain run, is also paid in CPU. The cold run cannot cost less than one chainer run as long as a capture must run, so I see two replacements:

1. Drop the concurrent check run (implemented: P2D_COLD_VERIFY=struct). The output is printed after the structural checks. Measured: 73.9 s wall, one chainer run of CPU per miss, and the printed output equal to plain on 40 of 40 files. The risk is a capture whose expanded output differs from plain while staying well formed, which the default mode would catch before printing. I did not make it the default: the guardrail asks for the plain-output check on every miss.
2. Skip the capture for edited programs (proposal, not implemented; more than 2 hours). P2B's fast-edit check already decides when an edit is covered. For a covered edit, the replay could be rebuilt from the previous version's capture plus the edit, with no chainer run on the miss. The first run of a new program would still need one.

Item 3's profile (prof/): process start plus the chainer import is 62-69 ms and is the floor of every run. The replay header adds 5 ms, the kernel load about 0 ms, and the key check on a HIT 1-2 ms. One import! of a deferred-group file cost about 28 ms, so explicit_exists' 9 groups took 540 ms against 300 ms in place; that is now cut. On a miss the key costs 1-2 ms after the first program with the shared id memo (P2C: 160-175 ms per program). Files that re-measure as routed after these cuts include explicit_exists, base_rate_cache, negated_evidence_merge and or_inversion. evidence_semantics and negated_facts route in this run, but at or near 1.00x. Five files stay cost-kept, within 15% of the threshold. Their replay is the chainer's work plus a small overhead, because most of their queries have no native answer.

## Limits

- The default cold mode uses two chainer runs of CPU, with wall time about one run; struct mode uses one (see 5).
- Writer detection uses the cross-query state that p2d_state.py derives from the chainer image. Id counters (next-search-id keys, ctxid, particleid) are not treated as writes, because they only name fresh objects; the whole-file gate catches any printed difference. A space whose recorded content exceeds 256 KB, or a writer that ran more than once on the capture, stays on the chainer.
- The state-touching analysis is conservative. A directive is treated as touching state if any function it calls can, transitively, which may ingest earlier than needed. That costs speed, not correctness.
- The counter's id mapping (P2C's rule) leaves 8 ids uncounted as misaligned and 3 base_rate_cache ids under a shared fallback marker, although the router answers those queries natively.
- Run-to-run noise moves borderline files across the cost threshold. forward_backward_compose routed in the pilot and was kept in the final run.
- I could not push the branch: this host has no GitHub credentials, and git push failed with "could not read Username". The order says no push is needed, so the branch is committed locally in wt/p2d.
