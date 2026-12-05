sc-p1 v3 evidence (task t-2026-12-04-cettapack-sc-p1-staging-v3). Host protomega2 (4 cores, shared, load ~6), not vm2
(cos block answer 2026-12-04 21:01: timings here, labelled; no rerun elsewhere needed).
invalidation_chainer.json: acceptance 5 with the v3 key extension. The signature may now also include the chainer
build (sha of the image's .metta + lib/*.metta, sigcache.py --chainer), because replayed static output depends on
it. KB: base_rate_acceptance_game_pettachainer (img2), seed 1204, kernel = the img2 cetta binary (a9b3a811+0014).
Result: 53/53 variants (50 single-atom KB edits, 1 rule TV edit, 1 kernel rebuild, 1 one-line chainer source edit)
-> signature mismatch + rebuild (MISS, new key); 0 stale HITs; the comment/whitespace control keeps the signature.
Command: CHAINER=tmp/scp1/img2 python3 bench/sc1/test_invalidation.py <img2>/examples/base_rate_acceptance_game_pettachainer.metta bench/s1/kernel/export_kb3.py <img2>/cetta '' tmp/scp1/inv3 1204
