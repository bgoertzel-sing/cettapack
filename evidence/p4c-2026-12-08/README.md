# P4C evidence (t-2026-12-08-cettapack-sc-p4c-scale-test)

Branch hive/t-2026-12-08-cettapack-sc-p4c-scale-test, from cettapack main 5ebced9 (P4B merged as PR #42). Host pop-os (8
cores, 15 GB, shared with ProtoCosmo2's wmtm watch); every job at nice 19. Design and results: docs/p4c-scale-test.md.
Report: RESULT.md.

## Code and builds

- Hash-consing: bench/s1/kernel/export_kb3.py hashcons(), bench/sc1/cpx/cpx_exp.c hashcons() (commit 1eac5ee; the C
  Q-line fix ebe64a7, found by p4c_regress.sh). Default on; K3_HASHCONS=0 gives main's bytes.
- CPX_SNAP_SHARE (opt-in) in cpx_exp.c: 3b279f1. Byte-identical on 97/97 corpus programs (scale/snapshare_corpus.txt).
- Scale test: bench/sc1/p4c/ (pln_prune.c, p4c_table.py, p4c_replay.py, p4c_seeds.py, p4c_scale.sh,
  p4c_export_scaling.sh, p4c_regress.sh, p4c_snapshare_corpus.sh).
- Binaries (gcc 11, -O2 -ffp-contract=off): t_cc (this tree, ebe64a7) 5fc483b7cef05620; main 5ebced9's t_cc
  d5049c56815d1ccb (= P4B's); pln_kernel4 755a16e634f5b485 (source unchanged); pln_prune d6378d7a06b48876; t_exp
  (scale run) 40537a6f0f0d03f0; t_cert 1dd658e3291757eb; cetta 40a16c29db2c14b5; tv_formulas.metta 47cc63d8....

## Commands

- Scale test: bench/sc1/p4c/p4c_scale.sh scratch/p4c/scale 3 (scale/ledger.txt is its log; tables in scale/st, replays
  in scale/rp, seeds in scale/seeds, gzipped DAGs and certificates). The family file (72 MB) is not committed:
  python3 bench/s1/gen_w4.py --paths 100 regenerates it (sha256 fb1a275c448a710f22dfd4ef9f82b2ad4662724a5949272447d6b2d7ceb39af2).
- Export scaling: bench/sc1/p4c/p4c_export_scaling.sh OUT "10 20 40 100" 3000000 (scale/export_scaling.txt); 10x export
  profile (gprof, CPX_SNAP_SHARE=1): scale/export_profile.txt.
- Py vs C: OUT=scratch/p4c/cmp_after PYJOBS=2 bench/sc1/cpx/p2c_cmp.sh under ulimit -v 4.5 GB (exporter/cmp_after.out).
  The first run, on the C version with the Q-line bug, is kept as exporter/cmp_after.buggyC.out.
- Hash-consing regression: bench/sc1/p4c/p4c_regress.sh corpus.tsv OUT (exporter/regress.tsv; the buggy-C run
  exporter/regress.buggyC.tsv found the bug); w2 before/after DAG, map and exact values in exporter/w2/.
- Acceptance: scripts/chain.sh (P4B's chain with this task's paths and main 5ebced9, plus the P4A w2 timing with
  hash-consing off), then scripts/rep2.sh (suite RUNS=3 again), then scripts/collect.sh. A first chain on the buggy C
  build was killed in its suite step (logs/chain.buggyC.log); nothing from it is used.

Chain timeline (logs/chain.log, UTC 2026-12-08): start 03:12 at ebe64a7 (dirty 0); pilot 03:14; suite rep1 03:14-03:31;
1a 03:31-03:50; flags off 03:51-03:52; fixtures and joint 03:52-03:53; P4A w2 checks; timing (hash-consing on) to 03:55;
timing with K3_HASHCONS=0 to 03:56; CHAIN_DONE. Then suite rep2 03:56-04:16 (scripts/rep2.sh) and the cost-gate A/B
04:17-04:24 (scripts/ab.sh, acceptance/costgate_ab.txt). During the chain I committed docs and bench/sc1/p4c scripts
only (5b3d37b; nothing on the accept path), so later steps log head=5b3d37b. The binaries are the chain's own builds
from ebe64a7. Suite rep1 overlapped my scale run, export-scaling probe and CPX_SNAP_SHARE corpus check (nice 19, load
about 3-4). rep2 and the A/B ran with nothing else of this task running. Load from other users stayed at about 3 throughout.

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)

| gate | how | evidence |
|---|---|---|
| known-answer canary through the production path | w4 (S1's file, sha 45a0711a) through the same t_exp and kernels: 20/20 answers bit-equal to pln_kernel4 --exact and equal to S1's kernel2 answers (bit-exact to the chainer in S1); CPX_SNAP_SHARE byte-identical on it | scale/ledger.txt, scale/canary |
| known-answer canary for the new tools | the replayer rejects 12/12 seeded bad certificates with the expected reason, accepts 2/2 nulls; p4c_regress.sh caught a real bug (the C Q line) before any acceptance number was taken | scale/seeds, exporter/regress.buggyC.tsv |
| a second implementation | exact answers: pln_prune vs pln_kernel4 (separate binaries) 200/200 bit-equal; certificates: p4c_replay.py (exact rationals, written from tv_formulas.metta via p3a_replay.py) vs the C kernel; hash-consing: Python vs C byte-identical | scale/st, scale/rp, exporter/cmp_after.out |
| per-unit structural check | p4c_table.py refuses (rc 1) on any answer not contained, any measured error above its bound, any round that differs from the first, any exact-kernel bit difference; the family export is checked for N, ops and 200 roots; the acceptance chain's per-file gates | scale/st/sum_*.txt, scale/ledger.txt |
| pilot before long runs | w4 then 2x before 10x; the chain's pilot (direct ACCEPT, forced bad certificate rejected) before the suite | scale/ledger.txt, logs/chain.log |
| ledger | this README, scale/ledger.txt, logs/chain.log | |
