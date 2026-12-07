# P3B evidence (t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures)

Branch hive/t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures, from P3A's branch at c72bc56 (P3A passed review; its PR
is not merged: origin/main is 1048a41, P2H). Host pop-os (8 cores, shared). Design: docs/p3b-coverage-fixtures.md.
Numbers: RESULT.md.

## Builds and inputs

- t_cc and t_cert: P3A's builds, copied unchanged (scratch/p3a/t_cc sha256 b3cd45f4945f5597, t_cert 1dd658e3291757eb;
  P3B changes no C file on the router path).
- t_cert_all (w2 only): bench/sc1/cert/t_cert.c of this branch (option --all), built as P3A's t_cert:
  gcc -O2 -ffp-contract=off -Wall -I$C -o t_cert_all t_cert.c $C/cettapack_export.c $C/cettapack_cpx_term.c
  $C/cettapack_cpx_util.c -lm with C=scratch/p2c/build/cetta-sc1/src; sha256 6f53c6a3239796da.
- Images: copies of P3A's (scratch/p3a/img, img_acc, img_ed), acc_* removed; cetta 40a16c29db2c14b5 in all.
  img_fx and img_sp are copies of img for the fixtures.

## Commands (scripts/ holds copies; env.sh sets LD_LIBRARY_PATH, TCC, FE_CHECK, P3A_TCERT)

- scripts/chain.sh (detached, every timed step under flock /tmp/cettapack-bench.lock, sequential): pilot (4 programs,
  P3A_FORCE_BADCERT on base_rate_cache), suite RUNS=3 (served_run.sh -> e2e_run.sh, which starts the long-lived checker
  once for the suite and passes P3B_CHECKD_DIR -> accept_p2f.sh with P2F_EDIT=1, P2H, P3A and P3B on by default), the
  snapshot of the suite's replay files (suite_x), 1a RUNS=3 (acc_chain.sh; accept_p2f.sh starts its own checker), its
  snapshot (acc_x), flags off (flagsoff.sh MODE=same and MODE=maint against main 1048a41), P2H's fixtures
  (p2h_fixtures.sh, unchanged), the quantum fixtures (p3b_qfixtures.py, checks on and --disable-checks), the
  partial-stream fixture (bench/sc1/lazy/sp_fixture.sh, unchanged), joint tests.
- scripts/post.sh: the router context of every certificate the runs wrote; the reference census; an independent re-check
  of every router certificate with fresh processes (this head and 22aaa93, the code the runs used); coverage drops
  (p3b_coverage_seeds.py: the review's 3 + 10 own on the suite certificates; 2 per 1a certificate) and the same drops
  under P3A's replayer (c72bc56); reference drops (p3b_ref_seeds.py, 10); w1/w3/w4 (p3b_w134.py) and brag
  (p3b_brag.py) with both references and --coverage all; w2 (p3b_w2.py); independence (P3A's p3a_independence.py and the
  checker daemon's loaded modules); checker timing before/after (p3b_checker_timing.py, 3 repetitions, under the lock);
  the partial-stream evaluation.
- scripts/collect.sh copies the outputs here.

## Code during the runs

- The chain started at 3fe68a5 (dirty 0). 22aaa93 was committed at 19:56:14Z, as the pilot ended and the suite started
  (served_run.sh's header says head=3fe68a5 dirty=1: its two files were being committed). 22aaa93 adds the MODULES probe
  to p3b_checkd.py (a request the router never sends) and the timing driver (not on the router path). The suite's
  checker daemons started at 19:56:15Z, the 1a and fixture runs later: every run used 22aaa93's code.
- About 19:56:50-19:57:14Z an inert option (--tcert-all) was briefly present in wt/p3b's p3a_emit.py before it was moved
  to a separate worktree (wt/p3b-dev) for the w2 work; the suite's emitter daemon had already imported the module.
- After CHAIN_DONE: 4dd1792 (coverage reader as a regex tokenizer; the w2 options, all inert unless given; reference
  seeds; design doc) and 10c2e52 (the replayer's s-expression printer rewritten for the independence check; p3b_checkd.sh
  start detaches the daemons' stdout). post.sh ran at 10c2e52 and re-checked every router certificate with this head and
  with 22aaa93's replayer: 52/52 ACCEPT with both (certs/recheck.out). The coverage reader found the same 149 native
  calls in all 91 replay files with both versions (RESULT.md).
- post.first.log: post.sh's first run at 4dd1792, stopped in its timing step (the timing driver waited for EOF on the
  daemons' stdout; fixed in 10c2e52). timing/ is a clean rerun under the lock at 10c2e52.

## Sanity-gate ledger (docs/EXPERIMENT_SANITY_GATE.md)

| check | expected | observed |
|---|---|---|
| known-answer canary through the production path | direct's 3 answers certified via the long-lived checker, ACCEPT with covered=3 | logs/pilot2.key.log: P3A_CERT e2e_direct ACCEPT, via=checkd for emit and replay |
| bad-certificate canary through the production path | P3A_FORCE_BADCERT=e2e_base_rate_cache: REJECT TV_MISMATCH through the daemon, replay and key dropped, FINAL chainer | logs/pilot2.key.log |
| coverage canary | the P3A review's three drops rejected COVERAGE_MISSING; under P3A's replayer the same drops are accepted (the check is what rejects them) | coverage/covseeds.out, coverage/covseeds_p3a.out |
| per-unit structural check | the router puts no pack whose certificate is not accepted; a certificate without coverage or references is not accepted | accept_p2f.sh vcommit (unchanged from P3A); replayer checks |
| pilot before the long runs | 4 programs, then the chain | pilot2 19:54-19:56Z, suite from 19:56Z |
| fixtures load-bearing | with the checks disabled the quantum fixtures fail | fixtures/quantum_checks_disabled: 6 of 13 cases FAIL |
| failure modes | a replayer that misses a dropped query (P3A's), one that accepts a missing reference, one that accepts nothing (null controls) | coverage/, references/, null controls 39/39 and 62/62 |
