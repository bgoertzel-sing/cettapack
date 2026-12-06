# P2B v2, review 1 fix (t-2026-12-06-cettapack-sc-p2b-p5-p7-v2, result 2), pop-os, 2026-12-06

Review 1 (reviewer.claude) found that the P7 (c) refusal set was incomplete:
1. a fold-on-fold cycle through a second fold was served. f1 folds (P $n $v) into (T1 t), f2 folds (T1 $v) into (T2 t), and a rule
   derives (P z 5) from (T2 $t). The exporter answered (T2 8) and (T1 8), a self-referential fixpoint.
2. a self-cycle whose fixpoint is reached at once was also served: the result (Total all 0) matches the fold's own pattern and adds 0.

## Fix (bench/s1/kernel/export_kb3.py, ground_fold)
- Cause 1: the cycle check propagated fold names only through rule premises (d[2]). A fold rule's derivation records a
  `foldall-cpu` marker in place of its elements, so (T2 8)'s dependence on f1 was lost. The check now also follows each fold
  derivation to the elements that fold counted (FE, taken from the evaluated fold outputs).
- Cause 2: at the fixpoint the loop broke with `outs` still holding the previous round's evaluation, whose element lists had been
  computed before the fold results were in the closure. `outs` is now the final round's evaluation, so a fold's own result is in its
  element list when it matches the pattern.
- An acyclic (stratified) fold-on-fold is still served. The order allows stratification, and the chainer gives the same answer.

## Checks (all with the fixed exporter; kernel gcc -O2 -ffp-contract=off; PYTHONHASHSEED=0)
- fallback/p5p7_fallback.txt: bench/sc-cov/p5p7_fallback.py, **17/17 PASS**, each case also run through the chainer (PeTTaChainer
  b0e24f9b image, scratch/p2b/img). The new cases are:
  - p7_c_cycle_fix (the reviewer's cyc0 shape): REFUSED "p7-c fold-on-fold cycle through (Total all 0)".
  - p7_c_cycle2 and p7_c_cycle2_t1 (cyc3, queries on (T2 $x) and (T1 $x)): REFUSED "p7-c fold-on-fold cycle through (P z 5)".
  - p7_pos_strat (acyclic fold-on-fold, review finding 5): served as (T2 13), STV (1.0, 0.9998000399670116), bit-equal to the chainer's
    answer `(by f2 (foldall-proof (by f1 (foldall-proof p1 p2))))`.
  Before the fix the three new negative cases FAILED, because the kernel answered them. The 13 previous cases are unchanged.
- suite/cmp_p2b_v3.tsv: p2b_suite.sh against evidence/p2b-2026-12-06/coverage/ref, **91/218 TV-exact, 88 atom-exact, byte-identical to
  v2's cmp_p2b_v2.tsv**. No suite id is affected.
- identity/ident_vs_eb4ae55.txt: p2b_identity.sh, OLD = the eb4ae55 exporter, 13 1a workloads + w4: **28/28 SAME, byte-identical to v2's file**.
- fe/: fe_run.sh and adv_run.sh (v2's scripts, with outputs in scratch/p2b-v3). verdicts.tsv has 294 rows (93 covered, 171 not covered,
  30 none) and equals v2's in every column except check_ms (column 7). adv.jsonl: 14/14 pass_verdict, equal to v2's except check_ms and gate_ms.
- tests/: kernel/joint 41 OK, kernel/joint_bounds 9 OK.
- 1a acceptance was not re-run. The change only runs when a KB has a FoldAll rule and K3_P7 is on. The exporter's dag, map and stderr on all
  13 1a workloads + w4 are byte-identical to eb4ae55 with the flags on and off (identity above). So the 1a router sees the same exports as in
  v2's acc/ run (39/39 GATE PASS, 2.96x).

## Reproduce
```
D=projects/cettapack/scratch/p2b-v3; W=projects/cettapack/wt/p2b-v2; P=projects/cettapack
gcc -O2 -ffp-contract=off -o $D/k3 $W/bench/s1/kernel/pln_kernel3.c -lm
python3 $W/bench/sc-cov/p5p7_fallback.py $W/bench/s1/kernel/export_kb3.py $D/k3 $D/fb $P/scratch/p2b/img
sh $W/bench/sc-cov/p2b_suite.sh $W/bench/s1/kernel/export_kb3.py $D/k3 $D/kv3 $W/evidence/p2b-2026-12-06/coverage/ref $P/scratch/p2b/img $D/cmp_v3.tsv
sh $W/bench/sc-cov/p2b_identity.sh $P/scratch/p2b-v2/main/bench/s1/kernel/export_kb3.py $W/bench/s1/kernel/export_kb3.py $P/scratch/p2b-v2/img/examples $P/scratch/p2b/w4.metta $D/ident
sh fe/fe_run.sh; sh fe/adv_run.sh
```
