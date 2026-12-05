rev1 F3: Not on a live query (flyingraven Pingu)

Run: no deny list (gen_nodeny.py, DEN empty). rc=0, 334 ms, 3/3 routed native.
Native (all 3): STV (0.9899962492728008, 0.9000632064000252); root X = max-conf over overlapping sources, which picks G6 = Not(M5).
Chainer (S1/S2 ref = test expectation): Sam (0.9636833710184354, 0.902011854694304); Pingu (0.49640488254968673, 0.9475028689003524).
Cause: the chainer refines the flies WBRP base-rate fold during search. Search 1 goes 1/6 -> 0.98999 c0.18 -> 0.5000018 c0.36 -> 0.43618 c0.414. Search 2 rejects several commits and accepts 0.41013 c0.441. The Not/inversion path consumes the refined values. The exporter snapshot freezes the first fold, so the native value is that of a different (earlier) base rate, not a Not-formula bug: G = (1-s, c) matches the chainer NotFormula.
Conclusion: these statements are search-dependent and stay on the deny list (search_dep.txt). With the deny list they route to the chainer and match it. Cost: native 334 ms total; the chainer fallback cost is in the w1 paired timings.
