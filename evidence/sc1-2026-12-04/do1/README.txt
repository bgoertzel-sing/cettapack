Do 1 signature cache (bench/sc1/sigcache.py) + acceptance 5 (bench/sc1/test_invalidation.py).
KB: PeTTaChainer b0e24f9b examples/base_rate_acceptance_game_pettachainer.metta (66 facts, 12 rules), seed 1204.
Result: 52/52 edits (17 add, 17 remove, 16 TV change, 1 rule TV edit, 1 kernel rebuild) -> signature mismatch + rebuild (MISS); 0 stale HITs; control (comment/whitespace rewrite) keeps the signature (HIT).
Kernel id here = sha of 0013 patch file (no cetta binary built on this host yet); kernel rebuild simulated by changing that file.
First run with edits sampled WITH replacement: 50/52, the 2 HITs were repeat removals of the same fact (identical KB, correct HIT); test now samples distinct facts.
Smoke: deductionrevision MISS 228 ms -> HIT 0.5 ms; cached dag/map byte-equal to direct export_kb3.py output.
