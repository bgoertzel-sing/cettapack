# P4D evidence (t-2026-12-08-cettapack-sc-p4d-weak-family)

Branch hive/t-2026-12-08-cettapack-sc-p4d-weak-family in wt/p4d, from hive/t-2026-12-08-cettapack-sc-p4c-scale-test at
60bc50a (P4C's PR was not merged when this task started; Supersedes: t-2026-12-08-cettapack-sc-p4c-scale-test). Host
pop-os (8 cores, 15 GB, shared with ProtoCosmo2's wmtm watch); every job at nice 19. Design and results:
docs/p4d-weak-family.md. Report: RESULT.md. ProtoMegaBot2's bench/sc-fe and route1a are not touched.

## Code

- bench/sc1/p4d/gen_w4d.py: the family (metta, and the DAG/map exactly as t_exp exports it).
- bench/sc1/p4d/pln_td.c: the top-down certified pruned kernel (spec p4d-td-1); includes P4C's pln_prune.c unchanged
  (its exact kernel is the one timed).
- bench/sc1/p4d/p4d_replay.py, p4d_seeds.py: the independent replayer and its seeded bad certificates.
- bench/sc1/p4d/p4d_scale.sh: the scale test end to end (canaries, family, oracle, timings, ablations, certificates,
  replay, seeds). p4d_summary.py: distributions from the tables. p4d_suite_strengths.py: the suite's strength survey.
- bench/sc1/cpx/cpx_exp.c: CPX_SNAP_SHARE on by default (CPX_SNAP_SHARE=0 restores the old path) and the indexed query
  scan (CPX_QINDEX, default on). bench/sc1/p4d/p4d_export.sh measures both.

## Commands

- Scale test: bench/sc1/p4d/p4d_scale.sh scratch/p4d/scale 3 (scale/ledger.txt is its log). The family (335 MB DAG,
  637 MB map) is not committed: python3 bench/sc1/p4d/gen_w4d.py --pool-depth 11 --top-depth 3 --pool 30 --queries 200
  --dag F.dag --map F.map regenerates it (sha256 in the ledger).
- Export: bench/sc1/p4d/p4d_export.sh scratch/p4d/export scratch/p4c/cmp_after/corpus.tsv 3 (export/ledger.txt,
  export/corpus.txt; export/export_profile_after.txt is gprof of the new default export at 10x).
- Acceptance: scripts/chain.sh (P4C's chain with this task's paths, without P4C's hash-consing-off timing), then
  scripts/collect.sh.

## Timeline (UTC, 2026-12-08)

05:33 accepted. 05:56-05:58 export run (export/ledger.txt). 05:57 first scale run: stopped at its pilot gate (2/20
pilot answers rejected by the replayer, 1-ulp confidence bound; scale/canary/ledger.pilotfail1.txt); replayer fixed
(29810c1). 06:02 scale run (scale/ledger.txt, head 29810c1): canaries, pilot 20/20, family 06:04, oracle 06:05, rounds
06:05-06:59, ablations, certificates 06:59-07:05, replay and seeds to 07:48 (P4D_SCALE_DONE 07:48:44Z). 06:09-06:57 acceptance chain
(logs/chain.log, head e7dd3ec, binaries built at its start). 06:59 cold-timing control (scale/st/cold_ledger.txt). The
chain and the scale rounds overlapped (load 4.2-5.5, all at nice 19).

## Sanity gate (docs/EXPERIMENT_SANITY_GATE.md)

| gate | how | evidence |
|---|---|---|
| known-answer canary through the production path | gen_w4d.py's direct emitter byte-identical (DAG and map) to t_exp's export of its metta on 3 pilot sizes; S1's w4 through pln_td: 20/20 bit-equal to pln_kernel4 --exact, nothing pruned (P4C's finding) | scale/ledger.txt, scale/canary |
| known-answer canary for the new tools | a DAG with one shared node: pln_td refuses (exit 9), the replayer rejects NOT_A_TREE; 15 seeded bad certificates on the family: 14 rejected with the expected reason and the null accepted | scale/canary, scale/seeds |
| a second implementation | exact answers: pln_td (P4C's evaluator) vs pln_kernel4, separate binaries, 200/200 bit-equal; certificates: p4d_replay.py (exact rationals, P3A's tv functions) vs the C kernel; export: new defaults vs P4C's exporter, byte-identical | scale/st, scale/rp, export/ |
| per-unit structural check | p4c_table.py refuses on any answer not contained, any measured error above its bound, any round that differs from the first, any exact-kernel bit difference; pln_td exits on a composition violation (7), a domain-guard failure (8) or a shared node (9); the family's closures checked for size and tree shape (st/size.txt) | scale/st/sum_*.txt |
| pilot before long runs | 118k-node and 1.06M-node families before the full one; the scale script's pilot gate (table and replay must pass) stopped the first run on a real disagreement; the chain's pilot (direct ACCEPT, forced bad certificate rejected) | scale/canary, logs/chain.log |
| ledger | this README, scale/ledger.txt, export/ledger.txt, logs/chain.log | |
