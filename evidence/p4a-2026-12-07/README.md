# P4A evidence (t-2026-12-07-cettapack-sc-p4a-w2-intervals)

Branch hive/t-2026-12-07-cettapack-sc-p4a-w2-intervals, from cettapack main 33f6af8 (P3B merged, PR #40). Host pop-os
(8 cores, 15 GB, shared). Design: docs/p4a-w2-intervals.md. Report: RESULT.md.

## Code and builds

- Code frozen at 896285e before the acceptance chain (dirty 0 at chain start, logs/chain.log). Commits after it touch only
  docs/, the timing summary script (bench/sc1/p4a/p4a_timing_summary.py, evidence tooling) and evidence/.
- pln_kernel4 (bench/s1/kernel/pln_kernel4.c + p4a_iv.h): gcc -O2 -ffp-contract=off -Wall -o scratch/p4a/bin/pln_kernel4
  pln_kernel4.c -lm, rebuilt by the chain from the frozen tree; sha256 755a16e634f5b485.
- t_cc (this tree's cpx_cache.c with the P4A declaration fields): gcc -O2 -ffp-contract=off -Wall -o scratch/p4a/bin/t_cc
  t_cc.c cpx_cache.c cpx_exp.c cpx_term.c cpx_util.c -lm in bench/sc1/cpx; sha256 edc5ad8553bbc0d8.
- main's t_cc for flags off (MODE=maint): built the same way from git archive 33f6af8 bench/sc1/cpx; sha256 b3cd45f4945f5597,
  identical to P3A/P3B's t_cc (a reproducible build of the same source).
- t_cert (the router's witness of the in-process kernel): P3A's build, unchanged, sha256 1dd658e3291757eb.
- pln_kernel3 (for the zero-change comparison): bench/s1/kernel/pln_kernel3.c, gcc -O2 -ffp-contract=off.
- Images (copies; never P3B's in place): scratch/p4a/img_s (suite, from scratch/p3b/img), img_acc (1a, from
  scratch/p3b/img_acc), img_ed (flags off, from scratch/p3b/img_ed), img_fx/img_sp (fixtures), and img (the P4A image:
  a copy of img_acc plus the override files examples/s0_w2_wmtm.decl and p4a_w2_{exact,badeps,epsexact,nodecl}.metta/.decl,
  copied to scripts/). cetta 40a16c29db2c14b5 in all; tv_formulas.metta sha256 47cc63d87fafa144ae9db05e48fd1718342256ba675aa964682a0f8f5c5a7d92.

## Commands (scripts/ has copies; env.sh sets LD_LIBRARY_PATH, TCC, FE_CHECK, P3A_TCERT, P4A_KERNEL)

scripts/chain.sh (detached; every timed step under flock /tmp/cettapack-bench.lock, sequential):
1. rebuild pln_kernel4 and t_cc from the frozen tree;
2. pilot: e2e_run.sh on 4 suite programs with P3A_FORCE_BADCERT=e2e_base_rate_cache (gate: direct ACCEPT and the forced
   certificate rejected, else stop);
3. suite RUNS=3 (served_run.sh -> e2e_run.sh -> accept_p2f.sh with P2F_EDIT=1, P2H, P3A, P3B on) and 1a RUNS=3
   (acc_chain.sh: accept_p2f.sh, summ_p2e, forced-fallback gate, TV-EQ, proof check), this tree's t_cc and replayer;
4. flags off against main 33f6af8 (flagsoff.sh MODE=same and MODE=maint; P4A outputs added to the forbidden list);
5. P2H's fixtures, the quantum fixtures (checks on and disabled), the partial-stream fixture, joint tests;
6. P4A: the contract test (p4a_contract_test.sh), the w2 served path (p4a_serve.sh: cold with the verification in the
   foreground, then warm, for the interval and the exact contract), the default (P4A_W2 unset: the chainer, compared
   with the b100 plain output), the forced bad certificate (P4A_FORCE_BADCERT=1), the oracle checks, the per-query table
   (p4a_ratio.py), the seeded bad bounds (p4a_seeds.py, seed 20261210), the budget table (p4a_eps_table.py), the
   zero-change check (p4a_zero_change.py), every P3B certificate replayed again (recheck_old.sh), the independence check,
   the FIFO timeout test (p4a_fifo_test.sh), the timing (p4a_timing.sh RUNS=3).
scripts/collect.sh copies the outputs here.

scripts/rerun.sh: the suite RUNS=3 again after the chain (run 1 had e2e_explicit_exists at 0.85x, below the 0.95x floor;
see RESULT.md). Every timed step of the rerun is under the same lock.

## Code during the runs

- The chain and the suite run 1 started at 896285e, dirty 0 (logs/chain.log, acceptance/e2e_rep1.log header). The 1a run,
  flags off and the rerun record head f457b43 (committed 21:58:30Z, during suite run 1): it adds docs/p4a-w2-intervals.md
  and bench/sc1/p4a/p4a_timing_summary.py (an evidence summarizer); no file on the router path or the served path changed.
- The binaries were rebuilt by the chain from that tree (pln_kernel4 755a16e634f5b485, t_cc edc5ad8553bbc0d8).
- Development runs before the freeze (scratch/p4a/t1, t2, timing_dev, fifo_dev, seeds_dev) are not evidence; their
  results match the chain's where they overlap.

## Sanity-gate ledger (docs/EXPERIMENT_SANITY_GATE.md)

| check | expected | observed |
|---|---|---|
| known-answer canary through the router (this tree's t_cc, replayer, ckd_call) | e2e_direct certified and accepted through the long-lived checker | logs/pilot.key.log: P3A_CERT e2e_direct ACCEPT via=checkd |
| bad-certificate canary through the router | P3A_FORCE_BADCERT=e2e_base_rate_cache rejected, dropped | logs/pilot.key.log: P3A_CERT_REJECT ... TV_MISMATCH, DROPPED; the chain gate checks both before continuing |
| known-answer canary through the P4A served path | the exact contract's served values equal the exact oracle bit for bit; the interval contract's contain it | p4a/oracle_check_p4a_w2_exact.tsv 14/14, p4a/oracle_check_s0_w2_wmtm.tsv 14/14 |
| bad-certificate canary through the P4A served path | P4A_FORCE_BADCERT=1: the replay rejects, no put, the next request is cold again | p4a/badcert/*.vlog (REJECT IV_NOT_CONTAINED); chain.log: next request lookup NOREPLAY, no accepted certificate |
| per-unit structural check | the served path puts only an accepted certificate; every timed native run's output equals the accepted output and every chainer run's the b100 plain output | p4a_serve.sh verify(); p4a/timing/times.tsv: 9 runs, 0 BAD |
| default off | P4A_W2 unset: the chainer, byte-identical to the b100 plain output | chain.log: "default (P4A_W2 unset): chainer output SAME as the plain b100 output" |
| pilot before the long runs | 4 programs, gate, then the chain | logs/chain.log pilot rc=0, gate direct_accept=1 badcert_reject=1 |
| failure modes the checks must catch | seeded bad bounds (36, 18 kinds) rejected; null controls accepted; a replayer that accepts a valid alternative is not counted as a catch (two seed generators were fixed when their certificates turned out valid) | p4a/seeds/seeds.tsv, confusion.tsv |
| the oracle is the full closure, never the chainer | p4a_oracle.py reads only pln_kernel4 --exact; chainer values are information only | p4a/oracle_values.tsv, p4a/chainer_b100.json, RESULT.md "the full closure and the chainer's limit" |
| reruns | a gate miss is rerun, never loosened | suite run 1 floor 0.85x (explicit_exists) -> rerun (acceptance/e2e_rep2.*) |

## Files

- logs/: chain.log (every step's verdict line), pilot logs, build logs.
- acceptance/: suite run 1 (e2e_rep1.*, key log, explicit_exists rounds), suite run 2 (e2e_rep2.*), 1a (acc_*), via counts.
- flagsoff/, fixtures/, tests/: flags off vs 33f6af8 (both variants), P2H/quantum/partial-stream fixtures, joint tests.
- p4a/: contract test; serve/ (served outputs, vlogs, both certificates, oracle values); badcert/; oracle checks;
  w2_answers.tsv (the per-query table); seeds/; eps_sensitivity.tsv; zero_change.tsv; recheck_old.out and
  p3a_seeds_regression.tsv; independence/ and indep_*.out; fifo/ and fifo.out; timing/ (times, ledger, steps, profile,
  summary.md).
