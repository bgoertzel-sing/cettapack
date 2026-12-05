# Where PeTTaChainer's search-dependent base rates come from (PeTTaChainer b0e24f9b, image-base lib)

1. Cache: &base_rate_cache rows (base-rate KB PATTERN TV SOURCE MODE), SOURCE in {user, computed, forward-approx}.
   Writers (chainer_utils.metta): store-base-rate! (user, set-base-rate); store-computed-base-rate! (skipped if user exists);
   store-forward-base-rate! (forward_chainer.metta L792-802, L996-1006; skipped on no-evidence or user).
   invalidate-computed-base-rates! drops all non-user rows on rule removal / KB fact removal (compiled_query_runtime L236-276).
2. Fold start (backward_chainer.metta L1395-1433, spawn-aggregate-goal-cached-or-live-heap): takes the FIRST matching cache row
   (collapse/match insertion order, no source priority). user -> commit cached tv. computed/forward-approx ->
   spawn-refining-aggregate-heap (L1360-1392): commit the cached tv as the INITIAL aggregate candidate, then schedule the child
   goal at base-rate-refine-score = 0.25*score (L1333). No row -> live aggregate (child goal, no seed).
3. Within a query: each child answer wakes the aggregate waiter (L922) and re-commits a new proof candidate (L1220-1238),
   invalidating live caches. A consumer popped from the agenda before the low-priority refinement children finish reads a
   partial fold value -> answer depends on agenda order (flyingraven Sam).
4. Across queries: after search-agenda-heap returns, harvest-base-rates (L2469 -> L2355-2385) stores each stored aggregate's
   CURRENT proof output as a 'computed' row; the next query seeds from it (brag ProbePaysOff refold across its 6 queries).
5. Commit filter (traced backward_chainer.metta L1748-1764, def L1777): when a stored aggregate finishes a new snapshot,
   base-rate-refinement-degrades? REJECTS it for base-rate finishes if the new STV confidence is lower than the currently
   committed proof's confidence (skipped when the aggregate is in &aggregate_forward_approx or there is no current pid).
   aggregate-snapshot-changed? then skips unchanged (result, evidence) pairs; otherwise commit-aggregate-snapshot-heap.
   => the committed fold value is the latest snapshot whose confidence is >= the previous one (confidence-monotone), not
   the final fold over all children. A static fixpoint reproduces it only if it knows which children had arrived at
   each confidence-increasing commit, i.e. the agenda order.
   Trace point for v5 instrumentation: L1748-1753 (pattern $_pattern, $agg-gid, $current-pid, $result in scope).
6. flyingraven Sam does not depend on search order (trace6 = the S1 traced lib plus a fold-commit println; canaries: 53 fold-commit lines, and stdout without them is byte-identical to the unpatched run).
   Sam (0.9636833710184354, 0.902011854694304) = merge(MP@L233, Not@L156), out6 numbering, the only exact pair (fr_sam6.py).
   Not@L156 <- MP penguinsDoNotFly <- inversion L55 over the COMPLETE Penguin fold (pinguPenguin, 0.98999624/0.18) and Bird fold (ravenBird+penguinBird, 0.98999853/0.36). It does not involve the flies fold.
   MP@L233 uses the birdFlies implication CTV. Its negative branch = HeuristicNegativeBranch: strength max(0,(sb-sa*0.99)/(1-sa)) = 0 for any flies rate below 0.98, and conf = 0.25*min(cBird, cFlies, 0.9).
   So the flies fold enters Sam ONLY through min(cBird, cFlies). Every flies fold with c >= cBird (0.3600004096) gives Sam bit-exactly: this holds for the final search-1 fold 0.43618/0.414, for 0.46587/0.387, for 0.41013/0.441, and for the test value 0.40/0.9. Folds with c < cBird differ by 4e-14 (0.5000/0.35999862), 8e-9 (0.99/0.18) and 6e-7 (1/6).
   Consequence: a static settled (all-children) fold reproduces Sam exactly, so no search reproduction is needed. Evidence: fr_sam_invariance.py/.txt (canary MP@L233 MATCH).
   Correction: the 10:31 note's claim that "Sam's Not path exists only with partial folds" was wrong. The sweep's EMPTY pairs compared different patterns.
7. brag (base_rate_acceptance_game_pettachainer) under trace6: 71 fold-commit lines. Canary 2: stdout without the fold-commit and cpu-out lines is byte-identical to s1tr5 (325 lines). All 6 answers match the tests.
   Generic patterns (XGood $V0, XProbePaysOff $V0): 0 rejected commits. Confidence rises at every commit, () -> pid12 -> pid15 -> final.
   The last XProbePaysOff commit before each answer is EXACTLY the fold over all its children: signal_X (0.9,0.8), plus one MP per XGood observation (true -> 0.8/0.9, false -> 0.1/0.9), with BaseRateAcc wsum/csum and conf csum/(csum+800). Result 6/6 EXACT (brag_fold_check.py/.txt).
   Per-contract patterns (XGood contractX, AcceptContract contractX): the first, low-information commit (e.g. Fast 0.2/1.7e-5) is kept, and the later derived-child folds are REJECTED (degrades? = true) because their confidence is lower.
   Answers: a variant example, brag_tv.metta, prints accept-tv for each test. Its fold-commit sequence is identical to brag's, so the search is unchanged. accept-tv = Reliable 0.94139/0.00135, Cheap 0.85550/0.00112, HV 0.94139/0.00135, Fast 0.49566/0.00097, Local 0.31620/0.00118, Fragile 0.0/0.00029. These are the derived proof values (e.g. Fast = MP@L276 over inversion L272 using the settled FastGood 0.2/0.0123 and FastProbePaysOff 0.29388/0.0121 rates), not the kept per-contract folds.
   Open: whether the kept per-contract folds (used only in the inversion side paths, e.g. L233-238) can change any accept-tv value. To be checked by replay.
   RESOLVED (10:51): goal-results returns one merged TV per output key, and the key is (type kb). Each accept-tv value is bit-identical to the last accept-MP output (Fast @L276), so neither the earlier partial-fold MPs nor the kept per-contract folds enter the answer. Verdict: brag is static-matchable over the settled all-children folds.
   Resolved: every accept-tv equals the 2nd MP snapshot, taken after the identity CTV (1.0 1.0)/(0.0 1.0) (Reliable L52, Cheap L121, Fast L276, Local L371, Fragile L427 in brag_tv.stdout). The 3rd snapshot, which passes through the inversion CTV built from the kept per-contract folds, is not returned. So the kept per-contract folds change no brag answer, and brag reproduces statically from the settled generic folds.
   QUALIFIER (11:55, reconciles with STEP2_SUMMARY.md): item 6 proves invariance to the FLIES fold only. Sam is still
   search-dependent through WHICH Not snapshot is merged: search 1 emits Not snapshots at L62, L68, L138, L156, L227
   (all ~0.0100037/~0.1347); the answer uses Not@L156, not the last one (L227). Merging with L227 misses by ~1e-8
   (see the notes for 11:55). So flyingraven Sam = YES (arrival order), as STEP2_SUMMARY.md says, but NOT because of the flies fold.
