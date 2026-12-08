# P4B evidence (t-2026-12-07-cettapack-sc-p4b-exporter-cycle)

Branch hive/t-2026-12-07-cettapack-sc-p4b-exporter-cycle, from cettapack main 572cf8d (P4A merged as PR #41). Host pop-os
(8 cores, 15 GB, shared). Design and findings: docs/p4b-exporter-cycle.md. Report: RESULT.md.

## Code and builds

- The fix: bench/s1/kernel/export_kb3.py and bench/sc1/cpx/cpx_exp.c (commits b9b067b, d19b1b7, 4ced458; the rule went
  through three versions, described in the design doc 2.3; 4ced458 is the final one and the acceptance chain ran on it).
- Evidence tooling, on no served path: bench/sc1/p4b/ (w2_chain.sh, w2_table.sh, p4b_contain.py, p4b_exactctx.py,
  p4b_hashcons.py).
- t_cc (this tree): gcc -O2 -ffp-contract=off -Wall t_cc.c cpx_cache.c cpx_exp.c cpx_term.c cpx_util.c -lm, sha256 d5049c56815d1ccb.
- main's t_cc for flags off: the same build of git archive 572cf8d bench/sc1/cpx, sha256 edc5ad8553bbc0d8 (= P4A's t_cc).
- pln_kernel4 (unchanged source), sha256 755a16e634f5b485; t_cert P3A's, 1dd658e3291757eb; cetta 40a16c29db2c14b5;
  tv_formulas.metta 47cc63d8....
- Images: scratch/p4b/img_s, img_acc, img_ed (copies of P4A's), img (P4A's w2 image with its override files).

## Commands

- Py vs C on the p2c corpus: bench/sc1/cpx/p2c_cmp.sh (97 entries, corpus.tsv), run with main's tree (cmp_before.out) and
  with this tree (cmp_after.out, under ulimit -v 4.5 GB so the known blowup program cannot exhaust the shared host;
  blowup_c_noulimit.txt is the C run of that program without the cap: CPX_MEMORY_LIMIT, as on main).
- Regression values: exporter/regress.tsv (pln_kernel3 --plain, pln_kernel4 --exact and proof_proto2.py on main's and
  this branch's Python export of every changed program); xcheck_exactctx.txt (this branch vs the literal
  exact-context diagnostic over the corpus).
- w2: scripts in bench/sc1/p4b; chainer outputs (the answer line), rc and time per run in w2/chain; containment per run
  in w2/contain (old = main's exporter, new = this branch's); the production b100 run in w2/prod; the table
  w2/w2_table.tsv; same-proof TV drift w2/w2_tvdrift.txt; witness evaluations w2/w2_witness.tsv.
  Budgets: 100, 500, 1000, 2000 for all 14 queries (w2_chain.sh IMG OUT 2 "100 500 1000 2000"); 4000 for q1, q2, q3,
  q6, q8, q11, q12, q13 (QS="1 2 3 6 8 11 12 13" w2_chain.sh IMG OUT 2 4000), TMO 1800 s, VMEM 6 GB. q6 and q11 timed
  out at 4000 (rc 124). Tables regenerated after the b4000 runs (w2_table.sh, w2_witness.sh, tvdrift.py); rows below
  4000 unchanged. w2/chain/killed/README: one early q0 b4000 run killed by hand, not a result.
- Acceptance: scripts/chain.sh (P4A's chain with this task's paths), then scripts/collect.sh.

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)

| gate | how | evidence |
|---|---|---|
| known-answer canary through the production path | pilot: the router on 4 suite programs with a forced bad certificate; direct ACCEPT and the forced certificate rejected before the long runs | logs/chain.log "pilot gate direct_accept=1 badcert_reject=1" |
| known-answer canary for the new tool | p4b_contain.py: main's DAG MISSING the q11 production proof P4A traced; a renamed rule inside a derivation MISSING; a renamed fold element CONTAINED-SKELETON only; witness mode reproduces the chainer's TV bit for bit where base rates agree (q0, q4) | w2/prod, design doc 5.1 |
| a second implementation of the rule | p4b_exactctx.py (literal exact context) agrees on every value: w2 14/14, corpus 96/96 | exporter/xcheck_exactctx.txt |
| per-unit structural check | every chainer run's rc and answer line recorded; killed runs deleted and rerun; P4A's served path and timing check every output (9/9 timed runs equal their reference) | w2/chain/*.rc, p4a_checks/timing |
| pilot before long runs | w2 b100/b500 before b1000+, the q11 b500 control before the table | logs |
| ledger | this README, chain.log | |
