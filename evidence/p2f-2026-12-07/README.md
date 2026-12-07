# P2F evidence (t-2026-12-07-cettapack-sc-p2f-edit-capture-skip)

Branch hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip from cettapack main a4a538f (P2E merged). Host pop-os, nproc 8.
Every timed run serialised with flock /tmp/cettapack-bench.lock. CeTTa: P2C's cetta-sc1 (scratch/p2d/cetta-p2c-final, sha256
40a16c29db2c14b5; P2F patches no CeTTa source). t_cc: P2E's (sha256 1e3e0fea085bea5c, copied). fe_check: built from the
unchanged bench/sc-fe/fe_check.c (gcc -O2 -lm; sha256 of the binary 3aebc98173d64a76, of the source bcbe8b82aaad9ab9).
Images: scratch/p2f/img_acc (make_image.sh; acc_chain.sh rebuilds it), scratch/p2f/img_ed (copy used only by the edit
harness; s1_w4.metta from scratch/s1-popos-run, sha256 45a0711a), scratch/p2f/img (copy of P2E's suite image).
Design: docs/p2f-edit-capture-skip.md. Results and discussion: RESULT.md.

## Code (bench/sc1/accept)
- accept_p2f.sh: the router (P2E's accept_p2e.sh plus the opt-in P2F_EDIT=1 path).
- p2f_synth.py: capture tag lines for a new version from the previous capture plus the edit; guard P2F_GUARD.
- p2f_lineage.py: records a verified version (after EQ and put) as the base for its next edit.
- p2f_edits.sh: edit-set harness (base version once, then per edit a p2e arm = accept_p2e.sh and a p2f arm = accept_p2f.sh).
- p2f_edit_table.py: tables + per-edit TSV.

## Runs (scripts/ holds copies of the scratch/p2f scripts)
- setup.sh: images, fe_check, t_cc.
- pilot1.sh, pilot2.sh: first runs (smokes; existential_residual, machine_failure_inversion).
- sets1.sh -> sets1/: all edits of the 7 S2 workloads with covered edits, 3 edits of each of 4 workloads whose base fe_check
  refuses, and s0_w3_benchgen; both arms; P2F_GUARD unset in the code of that time (7ced786: no guard), i.e. fe_check's
  covered verdict trusted as is.
- chain2.sh (run by watcher.sh after sets1, under flock): sets2/ (the guarded router, P2F_GUARD=deletes default, p2f arm on
  every covered TV / query_add edit of sets1; p2e arms linked from sets1), mm.sh -> mm/ (forced mismatch, natural mismatch,
  control; probation and 2 warm rounds), served_run.sh -> e2e_rep1 (suite, RUNS=3, P2F router), acc_chain.sh -> acc/ (1a,
  RUNS=3), genid_run.sh (flags-off identity against main), joint tests, flagsoff.sh (accept_p2f.sh with P2F_EDIT unset vs
  accept_p2e.sh), w4.sh -> w4/, w4_raw/.

## Added after chain2 (resumed worker, 2026-12-07 08:40-09:00 UTC)
- Flags-off recompare: scripts/flagsoff_cmp.sh on flagsoff.sh's runs (run-dir prefix in the skel's pln-load-args normalized)
  -> flagsoff/flagsoff_cmp.log: 4/4 SAME. The chain's "0 same" (logs/chain2.log) counted the per-run ccache path.
- Identity rerun: scripts/genid2_run.sh + scripts/p2f_gen_identity.sh (copy of bench/sc-cov/p2d_gen_identity.sh, tree side at
  default flags instead of CETTAPACK_P2D=0, ROOT set to wt/p2f) against main a4a538f -> identity/genid2_*.log: suite 56/58
  SAME (2 differ only in a traceback file path, as in P2E), 1a 13/13 SAME. identity/genid_run.log is the chain's invalid
  first run (CETTAPACK_P2D=0; summary grep counted file lists); identity/genid2_run.badroot.log an invalid rerun (ROOT wrong).
- scripts/sets2b.sh: guarded rerun of stationops_fold_inverse e0 (refused by the guard, missed by chain2's sets2 list):
  logs/sets2b.*, runs/sets2/stationops_fold_inverse/. tables/sets2.* regenerated with it.
- scripts/guarded_table.py -> tables/guarded.md (the default-configuration table).
- tables/mm.md regenerated after the p2f_mm_summ.py fix (injected column read from o/<name>.p2f.json).
- Exit status: every chain2 step rc=0 (logs/chain2.log); genid2, sets2b rc=0.
- Push: see RESULT.md.
