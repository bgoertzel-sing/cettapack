# p2b evidence (t-2026-12-06-cettapack-sc-p2b-p5-p7), pop-os, 2026-12-06

Branch hive/t-2026-12-06-cettapack-sc-p2b-p5-p7, stacked on ff7f692 (Phase 2A). cettapack main 041443c does not merge
cleanly into ff7f692 (conflicts in bench/s1/kernel/export_kb3.py and pln_kernel3.c), so it is not merged (order: "if it
merges cleanly").

Chainer: PeTTaChainer b0e24f9b (image = pettachainer/metta tree, identical to the b0e24f9b checkout, diff -r), CeTTa
cetta-base sha256 7446c483... (the S0/S1 pop-os binary). Kernel: gcc -O2 -ffp-contract=off. PYTHONHASHSEED=0 everywhere.

## coverage/ (acceptance 1, 2)
- ref/: chainer references regenerated on pop-os for the 57 p2a suite files + the new fixture
  pytests/py_conjunction_frontier.metta (bench/sc-cov/gen_py_cf.py extracts it from tests/test_pettachainer.py
  test_conjunction_frontier_keeps_individual_derivations; copy here). run_ref.sh, RUNLOG. forward_incremental_base_rates
  ran in 3 s here (it timed out on vm2), so its 4 ids are in the main table.
- cmp_p2a_ff7f692_popos.tsv: the p2a exporter + kernel (ff7f692) against these refs: 76 TV-exact of 216, per-id status
  identical to p2a's committed cmp_p9_review1.tsv + cmp_p9_review1_fibr.tsv (checked with diff on sorted id/status).
- cmp_p2b.tsv: this branch. Columns: id, status, #chainer STVs, #kernel answers, bound-atom check, binds/ground
  (bench/sc-cov/cov_cmp2.py; the TV-exact rule is cov_cmp.py's).
- changes_p2a_to_p2b.txt: every id whose status changed (16): 15 newly exact, py_conjunction_frontier#7 diff -> refused.
  No exact id lost exact.
- refused_p5p7.txt: all P5/P7 refusals in the suite (3).
Reproduce: bench/sc-cov/p2b_suite.sh EXPORTER KERNEL KDIR REFDIR IMG OUT.tsv

## fallback/ (acceptance 1 negatives, order "adversarial")
p5p7_fallback.txt: bench/sc-cov/p5p7_fallback.py, 13/13 PASS, with the chainer's own answer for every case.

## budget/ (soundness of the routed answer against the chainer's search budget)
- sweep_suite.txt: bench/sc-cov/budget_sweep.sh + budget_cmp.py on the 7 P5/P7 files, budgets 1..400 (test.metta rows
  are in floor_table.txt; budget_cmp.py does not find the 'test' stem).
- floor_table.txt: bench/sc-cov/budget_floor_table.py: literal budget, work w, floor 6+2w, smallest budget from which the
  chainer's answer is final. All 15 served suite queries and 3 forced positives (out of sample): min-full <= floor <=
  literal. Partial chainer answers ('x') exist below the floor for query_adds#13, test#33, test#35,
  query_compute_in_compound#5.

## identity/ (acceptance 3, flag off byte-identical)
ident.txt: bench/sc-cov/p2b_identity.sh: the 13 1a workloads and w4 (gen_w4.py, sha 45a0711a...), dag + map + stderr
of the p2b exporter with K3_P5=0 K3_P7=0 and with the flags on, byte-compared with ff7f692's exporter: all SAME.

## timing/ (acceptance 4)
export_cpu.txt: exporter CPU (min of 3) over the suite, p2a vs p2b. prof.txt: cProfile of the P5/P7 steps.

## acceptance/ (acceptance 3, 1a RUNS=3) -- see README there
