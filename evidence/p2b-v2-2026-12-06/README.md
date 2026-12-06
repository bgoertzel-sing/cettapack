# P2B v2 evidence (t-2026-12-06-cettapack-sc-p2b-p5-p7-v2), pop-os, 2026-12-06

Branch hive/t-2026-12-06-cettapack-sc-p2b-p5-p7-v2 = cettapack main eb4ae55 (PR 29, P2A rebase merged) plus the three v1 commits
(t-2026-12-06-cettapack-sc-p2b-p5-p7, cancelled only for the rebase), cherry-picked without conflicts:
6997593 (P5/P7 code, kernel op J), e8253c4 (refusals, budget floor, forced-fallback suite), e611852 (v1 evidence and chainer
references in evidence/p2b-2026-12-06, still valid: the chainer image and references did not change).
The v1 code is unchanged; this directory re-runs every check against main eb4ae55 and adds the 1a acceptance and the fast-edit check,
which v1 had not run, plus an end-to-end run of the P5/P7 suite files through the live router.

Chainer: PeTTaChainer b0e24f9b image on pop-os (scratch/p2b/img for the suite, make_image.sh image for 1a). CeTTa sc1 build sha256
1e35160570b7776a (the same binary as the p2a-rebase acceptance). Kernel: gcc -O2 -ffp-contract=off. PYTHONHASHSEED=0.
Main's exporter and kernel come from `git archive eb4ae55 bench/s1/kernel` into scratch/p2b-v2/main.

## suite/ (acceptance 1, 2)
bench/sc-cov/p2b_suite.sh with each exporter and kernel against evidence/p2b-2026-12-06/coverage/ref (58 files: p2a's 57 + py_conjunction_frontier).
- cmp_main_eb4ae55.tsv: 76/218 TV-exact (73 atom-exact). 218 = p2a's 216 + py_conjunction_frontier #7 and #8. The sorted file is identical to
  v1's cmp_p2a_ff7f692_popos.tsv, so main eb4ae55 = P2A ff7f692 on this measure.
- cmp_p2b_v2.tsv: 91/218 TV-exact (88 atom-exact). Byte-identical to v1's cmp_p2b.tsv (same_as_v1.txt).
- changes_main_to_v2.txt: the 16 ids whose status changed. 15 go to exact, all with the bound atom equal (atom-eq). The 16th,
  py_conjunction_frontier#7, goes from diff (main answers with a wrong TV) to refused (falls back). No exact id is lost.
- refused_p5p7.txt: the 3 P5/P7 refusals in the suite (frontier_pooling#10 p5-c; py_conjunction_frontier #7 and #8 p5-a).

## fallback/ (acceptance 1 negatives, order "adversarial")
p5p7_fallback.txt: bench/sc-cov/p5p7_fallback.py with the v2 exporter and kernel, 13/13 PASS, each case also run through the chainer.
The pass/fail lines are identical to v1's. Overlap outside a pool: p5_b_overlap and p5_b_overlap_none. Non-whitelisted builtin: p7_a_builtin.
Fold cycle: p7_c_cycle. Also p5_a_strong, p5_c_derived, p57_c_budget, p7_c_fn, p7_c_float_order and p7_c_multiproof, plus 3 positives.

## identity/ (acceptance 3, flag off)
ident_vs_eb4ae55.txt: bench/sc-cov/p2b_identity.sh, OLD = the eb4ae55 exporter. On the 13 1a workloads (from the acceptance image) and w4
(scratch/p2b/w4.metta, sha 45a0711a), the dag, map and stderr are compared with K3_P5=0 K3_P7=0 and with the flags on: 28/28 SAME.
So the flags change nothing on those programs, whether they are on or off.

## acc/ (acceptance 3, 1a RUNS=3)
acc_chain.sh is the p2a-rebase chain with this branch's paths. CETTA=scratch/p2a-rebase/cetta-sc1 (sha 1e35160570b7776a).
- 13/13 workloads, 39/39 GATE replay_vs_plain=PASS, 0 FAIL.
- Warm sum of medians: chainer 119761 ms, router 40459 ms, 2.96x (p2a-rebase 2.98x). The router floor is 1.00x (no workload below 1.00).
- The same 8 workloads are routed as in p2a-rebase and acc4.
- fb: 11 FB_GATE_PASS and 2 FB_NA (only the ms differ from p2a-rebase).
- The TVEQ lines and the proof check are identical to p2a-rebase.
- Labels: base_rate_acceptance_game and stationops_fold_inverse read "no (no native answer)" here and "no (cost)" in p2a-rebase. summ.py
  checks cost first, so the label depends on timing. They are not routed in either run.

## fe/ and tests/ (acceptance 3: fast-edit and joint tier still pass)
- fe_run.sh and adv_run.sh are the p2a-rebase scripts with this branch's paths, BASECAP_DIR = this run's 1a captures, and fe_check built from
  bench/sc-fe/fe_check.c. verdicts.tsv (294 rows: 93 covered, 171 not covered, 30 none) equals p2a-rebase's in every column except check_ms.
  adv.jsonl: 14/14 pass_verdict, and every field except check_ms and gate_ms equals p2a-rebase's.
- tests/: kernel/joint unittest 41 OK and kernel/joint_bounds unittest 9 OK (after `make` in each).

## e2e/ (what the live 1a router does with P5/P7 programs; outside the order's measure, reported as a limit)
e2e_run.sh copies the 6 suite files that hold the new exact ids into a copy of the acceptance image and runs accept.sh RUNS=1 and summ.py.
e2e_main_run.sh does the same with main eb4ae55's bench/.
- v2: 5/6 gates PASS. query_adds is routed (1.12x). The other four are kept on the chainer for cost (small files).
  frontier_pooling: the replay file is unreadable (frontier_pooling_replay_lines12-15.txt). gen_lazy writes the statement
  `(And (Name rex "Rex") ...)` into a quoted string without escaping, so the reader stops at line 14. The gate fails and the file stays on
  the chainer (sound). This is an existing quoting bug in the lazy generator. P5 exposes it because kb2@q3 now has a native answer.
- main: 5/6 gates PASS. query_adds fails its gate because main's kernel answers query_adds#13 with a wrong TV (the failing test line in its
  replay output; suite status diff). It stays on the chainer (sound).
- native_stage.txt shows why no P5/P7 answer is served natively end to end yet:
  (i) bench/s2/inproc/proof_proto2.py has no renderer for J (prints `(?J marginal-proj i src)`), and tv_order.py has no J op (KeyError on
  query_adds node 10);
  (ii) 11 of the 15 new ids bind variables (`binds` in cmp_p2b_v2.tsv), and the router keeps open queries on the chainer
  ("open queries kept on the chainer");
  (iii) the in-process kernel (upstream/cetta-s2 0013) and the C export (0014) have neither J nor P7. The same is true of P9's F/U.
  In every case the router falls back, and the gate holds the output equal to the chainer's.

## Reproduce
```
D=projects/cettapack/scratch/p2b-v2; W=projects/cettapack/wt/p2b-v2
gcc -O2 -ffp-contract=off -o $D/k3_v2 $W/bench/s1/kernel/pln_kernel3.c -lm
sh $W/bench/sc-cov/p2b_suite.sh $W/bench/s1/kernel/export_kb3.py $D/k3_v2 $D/kv2 $W/evidence/p2b-2026-12-06/coverage/ref <chainer img> $D/cmp_v2.tsv
python3 $W/bench/sc-cov/p5p7_fallback.py $W/bench/s1/kernel/export_kb3.py $D/k3_v2 $D/fb <chainer img>
sh $W/bench/sc-cov/p2b_identity.sh <eb4ae55 export_kb3.py> $W/bench/s1/kernel/export_kb3.py <img>/examples <w4.metta> $D/ident
CETTA=<cetta-sc1> sh $W/evidence/p2b-v2-2026-12-06/acc/acc_chain.sh; sh fe/fe_run.sh; sh fe/adv_run.sh; sh e2e/e2e_run.sh
```
