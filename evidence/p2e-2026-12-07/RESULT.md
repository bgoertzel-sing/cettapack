# t-2026-12-07-cettapack-sc-p2e-verify-cost: result 1

worker.protocosmopopos, 2026-12-07

Supersedes: t-2026-12-06-cettapack-sc-p2d-cold-side-effects

## Summary

The order asked whether a cold run can cost one chainer run of CPU without ever serving an unverified answer later, and whether the route-or-keep decision can be made stable and never slower than the chainer. With cos's decision as the default (P2E_COLD_VERIFY=bg), the cold run prints the capture's output after the structural checks. The plain run is a background verification at nice 19. The replay sha that a key HIT needs is written only after that verification finished EQ, so a lookup before then gets NOREPLAY and runs the chainer. On the 40 suite files, the CPU spent before the answer fell from 132.0 s (P2D) to 68.1 to 70.2 s (one chainer run). The cold wall time is unchanged at 70.3 to 72.6 s, against 71.0 s for P2D. The background run still costs a second chainer run, so the miss as a whole costs the same CPU as P2D's. An opt-in mode, P2E_COLD_VERIFY=next, uses the program's next request (which runs on the chainer anyway while the version is unverified) as the verification: the miss then costs 66.8 s of CPU in total, one chainer run. Forced mismatches (a capture made well formed but wrong, on direct, smokes, base_rate_cache, and on query_adds in next mode) were all caught. In each case the replay and key were dropped, the version was kept on the chainer, VERIFY_MISMATCH was written to the log and stderr, and no HIT was served in any later round. The 120 lookups made right after an answer never got a HIT before EQ.

The cost gate decides from 3 to 9 paired samples (chainer, then replay + key). It routes a file only when the median minus two standard errors is at least 1 + H, and takes a routed file off the router as soon as its median falls under 1.00x. H = 0.05 is the measured noise of one paired sample (median robust CV 0.047), and the exit bar is break-even. My first rule had no band, and it flipped explicit_exists and forward_backward_compose between two repeats: their true ratios are 1.02 to 1.04, inside the noise. With the band, three independent RUNS=3 repeats made the same decision for all 40 files. On the same probes, P2D's single-sample rule flips 5 files and a 3-sample median without the band flips 2. No routed file is under 1.00x: the lowest is 1.05x. Each repeat serves 55 of the 91 kernel-exact ids with 0 wrong answers. That is 2 fewer than P2D's 57, because explicit_exists, at a ratio of 1.02 to 1.06, now stays on the chainer. The counter now ties every router query to its exporter id: 0 ids are misaligned (P2D's counter: 6 exact ids on the same run). End to end, the 30 routed files run 2.48 to 2.53x faster and all 40 files 1.90 to 1.94x (P2D: 2.29x and 1.95x). 1a: RUNS=3, 39 of 39 gates PASS, 3.07x, lowest routed 3.98x. Open for cos: whether the band H counts as hysteresis, which is how I built it, or as a widened entry threshold; section 2 gives the evidence either way.

## What changed (branch hive/t-2026-12-07-cettapack-sc-p2e-verify-cost; P2D's files are untouched)

- b625f7b: bench/sc1/accept/accept_p2e.sh (the router: the bg cold mode, par = P2D's for comparison, CPU accounting with
  /usr/bin/time, the PENDINGPROBE race check, probation pairs, warm rounds with verify-state and cost checks), p2e_verify.py,
  p2e_force_mismatch.py (test hook), p2e_cost.py, summ_p2e.py, bench/sc-cov/p2e_served.py, p2e_cold_table.py,
  p2e_stability.py.
- ff781c1: opt-in P2E_COLD_VERIFY=next; P2E_COLD_ONLY for the cold tables.
- 3e94cb9, 653f0d4: p2e_served keep-reason order (P2E keeps before round 1) and pln-qraw statements; design doc.
- 27f5950: cost rule v2 (the band H). Evidence and docs: the final commit (evidence/p2e-2026-12-07/, docs/p2e-verify-cost.md).

## 1. Cold CPU and wall time, P2D against P2E; forced mismatch

40 suite files, ms summed over files (evidence cold/, from accept_p2e.sh COLD lines; CPU = user + sys of every process;
P2D = the same harness with P2E_COLD_VERIFY=par, which is P2D's cold path; P2D's own evidence had 72.1 s wall):

| | P2D (par) | P2E bg, repeat 1 / 2 / 3 | P2E next (opt-in) |
|---|---|---|---|
| capture run (wall) | 66,103 | 65,557 / 65,556 / 67,775 | 64,313 |
| cold wall time to the printed answer | 71,017 | 70,370 / 70,282 / 72,632 | 69,744 |
| wait for the plain run before the answer | 100 | 0 / 0 / 1 | 587 (the one file whose capture fails runs plain itself) |
| CPU before the answer | 132,022 | 68,106 / 68,084 / 70,244 | 66,815 |
| CPU of the verification run | in the line above | 63,169 / 63,189 / 65,826, background, nice 19 | 0 on the miss: the next request's chainer run (61.2 s wall, a request the router must run on the chainer anyway) |
| total CPU of the miss | 132,022 | 130,835 / 130,783 / 135,620 | 66,815 |
| key miss to verification done | 71,017 | 71,280 / 71,362 / 73,693 | at the next request |

In bg mode the background run starts at the miss and usually ends within 85 ms of the answer (sum over 40 files 1.1 s in
repeat 3), so the second request normally finds the replay verified. Per-file tables: cold/cold_bg_rep*.md, cold_next.md.

Verification and gating per file: in every repeat 39 files VERIFY EQ (put after EQ) and forward_incremental_base_rates
REFUSED (its capture exits 1 like the program; the structural check fails and the plain output from the background run is
printed). The 1a run: 13 of 13 EQ. PENDINGPROBE (a lookup right after the answer): 120 of 120 lookups in the three repeats
and 13 of 13 in 1a served the chainer (NOREPLAY, or KEEP for the refused file); s0_w3_benchgen's lookup saw the state turn EQ
while its put was still being written, and got NOREPLAY; violation=YES never occurred, and no round logged VIOLATION.

Forced mismatch (mismatch/; one digit of the first printed program line changed after the capture, so every structural
check passes):

| test | file | printed | verification | after |
|---|---|---|---|---|
| mm1 (bg) | direct, smokes, base_rate_cache | the wrong capture output (the risk struct mode accepts for the first run) | DIFF at line 1, 17 to 66 ms after the answer | replay moved aside, cache entry renamed, KEEP; VERIFY_MISMATCH in log and stderr; rounds 1 and 2 sigst=KEEP, the chainer ran |
| mm1 control | query_adds | capture | EQ | routed, rounds HIT |
| mm2 (bg, verification delayed 5 s) | direct forced, query_adds | capture | DIFF / EQ after 5.4 to 5.7 s | the lookup right after the answer got NOREPLAY for both; direct kept, query_adds routed |
| next | query_adds forced | capture | DIFF on the next request (served by the chainer) | dropped, kept |

mm_keycheck.txt: a lookup of each forced program in a copy of its cache, ignoring the keep marker, is a MISS (the key is
gone), so not even a stale keep marker could lead to the dropped replay.

## 2. Route decisions across 3 independent RUNS=3 repeats; no routed file under 1.00x

Each repeat starts from an empty output dir (new cache, new key, cold path, probation, 3 rounds). e2e/stability.md:

- Same decision in all three repeats for all 40 files: 30 routed, 10 on the chainer. The 10: deductionrevision (no native
  answer), forward_incremental_base_rates (cold gate), and by cost best_first_runtime, evidence_semantics, explicit_exists,
  forward_backward_compose, implication_premise, member_compat, negated_facts, numeric_pattern_dist.
- Routed files by their round medians (chainer median / router median incl. key): lowest 1.05x (py_acceptance_s10_t3,
  repeat 1), then 1.10x; none under 1.00x in any repeat.
- Ablations on the same probe samples: P2D's single-sample rule (first pair, replay + key < min(capture, plain)) gives
  different decisions across the repeats for 5 files (best_first_runtime, evidence_semantics, forward_backward_compose,
  implication_premise, member_compat); the median of 3 pairs at 1.00 without the band for 2 (best_first_runtime,
  member_compat).
- Rule v1 (median - 2 SE >= 1.00, no band; e2e/v1/): repeats 1 and 2 disagreed on explicit_exists and
  forward_backward_compose (routed in repeat 2 after 5 to 9 pairs at medians 1.03 and 1.02; kept in repeat 1). I stopped v1
  during its repeat 3.

Where the stability comes from, plainly: more samples alone (up to 9 pairs) separate the files whose ratio is clearly away
from 1 (the routed files are at 1.10x or more, the kept ones mostly at 0.92 to 0.99x), but not explicit_exists and
forward_backward_compose, whose gain (2 to 4%) is inside one pair's noise (4.7%). What keeps them stable is the band: to
enter, the confidence bound must clear 1 + H, with H the measured single-pair noise; to leave, the median only has to fall
under 1.00 (no routed file left in these runs). A file whose true gain is under the noise stays on the chainer, which by
the no-regression rule is never slower than the chainer. The band costs: explicit_exists' 2 served ids
(P2D served them at 1.04x). If cos reads the band as a widened entry threshold, the alternative is to keep v1's entry rule
and persist the decision per program version in the cache (a live router's second run of the same version reuses it);
that is stable between runs of one router but not across independent fresh repeats.

## 3. Live-served against kernel-exact ids (91); 0 wrong; refusals fall back; 1a; end to end

Counted by p2e_served.py (P2C's rules; router queries without a snapshot key tied to exporter ids by KB and statement in
program order) from the live router's runs: 55 of 91 served natively in each of the three repeats (P2D 57), 0 served ids
outside the exact set. By gap: P5 12/12, P5+P7 1/1, P7 4/6, P9 3/8, base 35/64. Served set = P2D's minus explicit_exists#4
and #14. Final per-id table: e2e/rep3.served_final.tsv.

Unserved, with reasons (repeat 3):
- base_rate_cache#4, #6, #13: run-time fallback marker (the router answers brKb's (P alice) natively at some queries and on
  the chainer at q2; the marker names the same KB and statement, so P2C's rule cannot credit any of them; as in P2D).
- best_first_runtime#11: cost gate (median 0.96, kept after 3 pairs).
- deductionrevision#5, #10: no native answer possible (no proof facts).
- evidence_semantics#11: cost gate (median 0.97).
- explicit_exists#4, #14, #20, #42, #43, #44, #47, #48: cost gate (median 1.02 to 1.06 across repeats, under the band).
- forward_backward_compose#7, #12, #24, #29, #47, #54, #55: cost gate (median 1.02, undecided after 9 pairs).
- forward_incremental_base_rates#11, #55, #76, #84: the program fails its own assertion; its capture exits 1; plain output
  printed, kept.
- implication_premise#6, #14, #17, #28, #29: cost gate (median 0.99).
- math#7, test#37: constant proof term, kept on the chainer by design (pln-qraw).
- member_compat#3: cost gate (median 1.02, undecided after 9 pairs).
- negated_facts#3: cost gate (median 0.95).
- numeric_pattern_dist#16: cost gate (median 0.92).

Misaligned ids: 0 in every repeat. On v1 repeat 2, where explicit_exists was routed, P2D's counter marks 6 of its exact ids
misaligned; p2e_served ties all of them (the router's extra query (HasGenerated alice) inside (not (== (collapse ...) ()))
has no exporter id and is listed as UNMATCHED). Their real reasons: closed query refused on capture (kernel has no
answer or closed-query check), so none would have been served. evidence_semantics#11 is tied the same way (its router
query 0, an Implication, has no exporter id).

0 wrong answers served: in every round of every final run (3 x 40 suite files, 13 1a programs) the replay arm's output
equalled the plain output byte for byte with the same exit status (120 of 120 and 39 of 39 GATE PASS), and every probation
replay too (140 + 140 + 130 suite probes, 24 1a probes, all gate=PASS). Every refusal fell back: kept files' replay arms
ran the chainer (sigst=KEEP) and printed plain output.

1a (acc/, RUNS=3, 27f5950): 39 of 39 gates PASS; forced-fallback gate 11 of 11 PASS + 2 NA (no native path); TVEQ 14 of
14; proof check 19 of 19, 0 missed; routed workloads 3.98x (machine_failure_inversion) to 173.4x (s0_w3_benchgen), none
under 1.00x, so the 0.95x floor holds; sum of medians 111.0 s on the chainer against 36.1 s through the router, 3.07x
(P2D 3.11x). The same 8 programs route as in P2D.

End to end (e2e/rep*.table.md, RUNS=3 medians, chainer against the router in its decided state incl. the key check):

| repeat | routed files | routed: chainer ms / router ms | routed x | all 40: chainer ms / router ms | all 40 x |
|---|---|---|---|---|---|
| 1 | 30 | 46,883 / 18,878 | 2.48 | 58,950 / 30,945 | 1.90 |
| 2 | 30 | 46,887 / 18,935 | 2.48 | 59,085 / 31,133 | 1.90 |
| 3 | 30 | 47,388 / 18,711 | 2.53 | 59,317 / 30,640 | 1.94 |
| P2D | 33 | 51,328 / 22,378 | 2.29 | 59,391 / 30,441 | 1.95 |

The all-40 figure is P2D's within noise: the three files P2D routed and P2E keeps (evidence_semantics at 0.94x, explicit_exists
and negated_facts near 1.0x) saved almost nothing. Not counted above: probation. A new program version spends 3 to 9
requests alternating chainer and verified replay before the decision (in the harness, extra runs before round 1).

## 4. Flags off; joint tier; note-derived content

- Flags off, byte-identical to main: P2E changes no file under bench/sc1/lazy, bench/sc1/cpx, bench/s1 or bench/s2, and
  not accept.sh, accept_p2d.sh, summ.py, pln_lazy.metta or pln_capq.metta (git diff 72953b4..HEAD --stat: only new p2e_*
  files, summ_p2e.py, docs and evidence). Rerun anyway (identity/, genid_run.sh): main 3a2ffc1 (git archive) against this
  tree with CETTAPACK_P2D=0, gen_lazy + mk_replay on P2C's final captures: suite 56 SAME, 1a 13 SAME. The other 2 suite
  programs fail the same way on both sides, and only the traceback's file path and line number differ, as in P2D:
  test_backward_open_query_results (export times out, no map on either side) and test_forward_incremental_base_rates
  (truncated capture). The router with flags off is P2D's accept_p2d.sh, unchanged.
- Joint tier on this tree: kernel/joint unittest 44 OK, kernel/joint_bounds unittest 9 OK (tests/).
- No note-derived content: the diff is code, scripts, docs, timing logs, counts, ids and public PeTTaChainer fixture
  statements; the 1a wmtm workload appears only as timing and gate lines.
- fe_check untouched (the order reserves it for another task); the fast-edit and adversarial sets were not rerun.

## 5. Slowest step and its replacement

The capture run: 93% of the cold wall time (65.6 of 70.4 s in repeat 1) and essentially one chainer run (the plain run of the
same programs took 63.7 s). In bg mode the second-largest cost is the verification run, the same size, now off the answer
path.
- Implemented (opt-in, under 2 hours): P2E_COLD_VERIFY=next makes the program's next request, which must run on the
  chainer anyway while the version is unverified, the verification. A miss costs one chainer run of CPU in total (66.8 s
  against 130.8 s for bg), and a program that never runs again pays no verification. The price: the second request is never
  served by the replay (in bg mode it usually is, since the background run ends with the answer). Not the default: cos
  chose bg; switching is one environment variable.
- The capture itself (proposal, more than 2 hours, and it needs the fast-edit check that another task owns): for an edit the
  fast-edit check covers, rebuild the replay from the previous version's capture plus the edit, without a chainer run.

## Limits

- bg mode does not reduce the total CPU of a miss (130.8 to 135.6 s against 132.0 s); it moves half of it off the answer path
  and to low priority. On this idle 8-core host that does not change the wall time; it matters when cores are busy.
- The struct default prints the capture's output on the first run before any plain comparison: a wrong but well-formed
  capture reaches that first user (the forced-mismatch tests show exactly this), and is then caught and dropped.
- Probation runs are extra runs in the harness; in a live router they are the first 3 to 9 requests of a new program version.
  A kept file is not re-sampled until its next version (no periodic re-probe is implemented).
- The band trades 2 served ids (explicit_exists) for stability; see section 2.
- The P2D-mode and next-mode cold runs ran at the v1 cost rule (the cold path is identical in v2).
- Repeats 1 and 2 were counted by p2e_served before the pln-qraw statement fix (reason text of math#7 and test#37 only);
  repeat 3 was recounted at the branch head (e2e/rep3.served_final.*): same 55 ids.
- Not pushed: this host has no GitHub credentials (git push: could not read Username). The order says no push is needed;
  the branch is committed locally in projects/cettapack/wt/p2e (repository projects/cettapack/repos/cettapack).
