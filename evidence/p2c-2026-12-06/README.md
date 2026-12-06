# P2C evidence (t-2026-12-06-cettapack-sc-p2c-live)

Started from cettapack main 1217669 (P2B merged). The final runs are at branch head 3791fb8. The later commits add only evidence, docs and reporting.
Binary: scratch/p2c/build/cetta-sc1 at build head a45c1b50. That is the a9b3a811 stack plus 0005, 0009, 0010, 0013, the p2c 0013 delta, and 0014 refreshed from bench/sc1/cpx at e19935c. cetta sha256 40a16c29db2c14b5. t_cc: scratch/p2c/t_cc_p2c (sha 1e3e0fea).
Host pop-os, nproc 8. Every timed run was serialised with flock /tmp/cettapack-bench.lock, one at a time.

## Commands
- Final chain: scripts/final_chain.sh. It runs flock /tmp/cettapack-bench.lock sh final_chain.sh, with SKIP_BUILD=1 for run 2. Run 1 rebuilt the binary.
  - acc/: CETTA=cetta-sc1-final TAG=acc TCC=t_cc_p2c sh acc/acc_chain.sh. That runs accept.sh RUNS=3 on the 13 1a programs, then summ.py, fb_gate.sh, run_tveq.sh and proof_check.py. Exit codes are in acc/acc_chain.log, all 0.
  - e2e/: IMG=img_acc TCC=t_cc_p2c sh scripts/served_run.sh e2e_final 3. That runs e2e_run.sh (accept.sh per suite stem, RUNS=3) on the 40 stems in scripts/e2e_stems.txt, then p2c_served.py. The table is from bench/sc-cov/p2c_e2e_table.py e2e_final.summ.out e2e_final.served.tsv.
  - fe/: fe_run.sh and adv_run.sh. fe_cmp.txt compares verdicts.tsv with evidence/p2b-v2-2026-12-06/fe/verdicts.tsv.
  - tests/: make, then python3 -m unittest, in kernel/joint and kernel/joint_bounds.
- cpx/: bench/sc1/cpx/p2c_cmp.sh (C against Python on the corpus; cmp_final.txt), the env variants, p2c_asan.sh (asan.txt), the t_cc smoke and t_ans_check. LOG.md is the port log.
- identity/: strat.log is p2c_strat_identity.sh (K3_FOLD_STRAT=0 against 1). kident_load.tsv is p2c_kernel_ident.py (in-process kernel against pln_kernel3). The flags-off gen identity, scripts/genid_run.sh, is in identity/genid_*.log.
- prerun/: P2B-state acceptance acc_pre (04b9597), the e2e pre-run e2e3 (f5b0f8d, 32 of 91), and run 1 of the final chain (e19935c, 50 of 91).

## Results (see RESULT.md)
- Served natively by the live router: 50 of 91 kernel-exact ids. P5 12/12, P5+P7 1/1, P7 4/6, P9 3/8, base 30/64. 0 served outside the exact set.
- 1a: 39 of 39 gates PASS, FB 11/11, proof 19/19, TVEQ 14/14, 3.09x, no routed workload under 1.00x.
- e2e: 27 routed suite files, 2.57x (43.4 s to 16.9 s). All 40 files: 1.81x.
- C exporter: 96 of 96 BYTE_EQ. Strat identity: 96 SAME plus 1 BOTH_TIMEOUT. Kernel identity: 215 of 215.
- Fast-edit verdicts equal P2B-v2's. adv 14/14. joint 41 OK, joint_bounds 9 OK.

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)
- Known-answer canary through the production path: the 1a acceptance programs, whose outputs are checked byte for byte against the plain chainer in every round, plus the fallback gate.
- Per-unit structural check that refuses bad results: the file gate, the capture-expanded check, the key HIT, and p2c_served's diagnostic run, which must equal plain byte for byte.
- Pilots before long runs: e2e2 to e2e7 subsets, and run 1 before run 2.
- Ledger: this file, scratch/p2c/STATE.md, and the hive progress log (scratch/p2c/hive.log).
