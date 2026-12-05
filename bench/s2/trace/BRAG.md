# brag (base_rate_acceptance_game_pettachainer): search-dependent base rates, traced (S1 trace s1tr5 r1; PeTTaChainer b0e24f9b)
Evidence: brag_trace.py -> brag_trace.txt (per query: INV inputs, accept-MP inputs vs break-even threshold, test result).
Within each query the XProbePaysOff fold refines as derived children arrive (e.g. 0.9/0.000999 signal-only -> 0.80899/0.0110 -> 0.74388/0.0121 for Reliable),
and accept-MP re-fires on each refined value. Fast and Local: the early accept-MPs are BELOW the threshold, and only the last one passes
(Fast 0.2/0.0136, 0.19697/0.0131, then 0.49566/0.00097 vs 0.3043; Local 0.1, 0.0981, then 0.31620/0.00118 vs 0.2857). Fragile: all 0.0 -> false.
What accepted? reads: accept-tv = query -> chainer -> goal-results(gid) = goal-merged-proof-ids = one merged representative per output key,
where candidate-output-key = (type kb) only (backward_proof_store L130, L1104, L1142, L1171), so it is ONE TV over the LIVE proofs at the end of the search.
Arithmetic check (out/s2t/brag_merge_check.txt): merging ALL accept-MPs would give Fast 0.2088 and Local 0.1075 -> FAIL, which contradicts the observed true.
So the earlier MPs (built on partial folds) are superseded, and accepted? reads the final MP on the COMPLETED ProbePaysOff fold.
(Inferred from code + arithmetic; not yet confirmed by a direct accept-tv print run.)
Across queries: the Reliable (Q1) and HighVolume (Q3) sequences are identical value for value, so this run shows no visible carry-over between queries
(harvest-base-rates does exist, MECHANISM.md #4, but it has no visible effect on brag's values).
Kernel verdict: the match is possible WITHOUT reproducing the search. Use the completed (settled) ProbePaysOff fold per query and threshold the final accept TV.
Cost: one static fold per XProbePaysOff pattern (same as the existing kernel br folds), plus the derived-children fold like flyingraven's flies rate.
