# P3A state (t-2026-12-07-cettapack-sc-p3a-certificates)

- 2026-12-07 10:58 PT: accepted (hive base f21d9f5). Worktree wt/p3a, branch hive/t-2026-12-07-cettapack-sc-p3a-certificates from P2H head 916651e (P2H not merged; report needs Supersedes line). Worker prompt: scratch/p3a-worker-prompt.md.
- Host clock prints MST; use date -u.

## Done (commits)
- 1aff730 emitter + t_cert, replayer, vacuous scope, gen_lazy dedup. f93a1be router wiring. dfe6d49 w134/brag scripts. 51b6973 profiling, lazy KB scan.
- dd31cae log wording. 2f3868c order_free own formulation. 64887d1 replayer restructure (independence). 63ddb96 served/Vs/answerpath scripts.
- docs/p3a-certificates.md drafted (uncommitted until the chain is done is fine; not on router path).
- Binaries: scratch/p3a/t_cc (b3cd45f4), scratch/p3a/t_cert (1dd658e3).
- Dev: pilot0e 40/40 ACCEPT; seeds0c 36/36 + null 40/40; w134_dev3 38/38; brag_dev 6/6; independence: stdlib only, no forbidden opens, 'other' shingles only generic.
- pilot2 (chain): forced bad cert -> TV_MISMATCH reject, key dropped, chainer; direct/py_acceptance ACCEPT.
- Two chain launches were stopped early (18:27Z, 18:29Z) to finalize the replayer before the acceptance runs (chain_aborted2.log).

## Running jobs
- chain.sh (pgid of "sh chain.sh", started 18:31:41Z, head 64887d1): pilot2 done; suite e2e_rep1 RUNS=3; then 1a acc_rep1; flagsoff same/maint; fixtures fx; joint tests. Log: scratch/p3a/chain.log. DO NOT EDIT router-path files while it runs.

## Next (after CHAIN_DONE)
1. python3 bench/sc1/cert/p3a_served_certs.py e2e_rep1 e2e_rep1.served.tsv ../p2b/ref REG TV img e2e_rep1.certs.tsv
2. w134 with acc_rep1/o plain outputs: p3a_w134.py w134 img t_cc t_cert acc_rep1/o ../p2h/w4/s1_w4.metta
3. brag: p3a_brag.py brag img t_cert
4. seeds: list from e2e_rep1/*/o/*.cert.json + acc_rep1 + brag + w134 certs; p3a_seed.py LIST seeds 10
5. answer-path: flock ... python3 p3a_answerpath.py answerpath 3 20 e2e_<8 stems> (IMG=img)
6. Vs table: p3a_vs_table.py e2e_rep1 acc_rep1 + w4/brag rows
7. independence on final certs; census over runs (vacuous); empty-pack open refusal demo.
8. evidence/p3a-2026-12-07, RESULT.md, TASKS.md, memory, hive result.
