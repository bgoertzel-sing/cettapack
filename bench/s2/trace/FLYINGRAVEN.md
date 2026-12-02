# flyingraven: base rate that depends on search, traced (S1 trace s1tr5 r1; PeTTaChainer b0e24f9b)
Folds, tagged by value (fr_fold_patterns.txt): prior-only 1/6 @1e-6; Penguin 0.98999624/0.18 (child pinguPenguin);
Bird 0.98999853/0.36 (children ravenBird, penguinBird); (IntSet flies) = THE search-dependent fold:
  0.5000018/0.3599986 (L92) = birdFlies fact 0.99/0.9 + derived Pingu-flies 0.0100/0.89999 (stdout L98)  [solved exactly]
  0.4361826/0.4139075 (L116), 0.4101259/0.4408619 (L224, last) = + further derived Pingu-flies variants (s~0.0100)
Consumer: only birdFlies' ImplicationCTV negative branch (HeuristicNegativeBranch, tv_formulas L225-236):
  s = max(0,(sb - sa*0.99)/(1-sa)) = 0 for every flies value; c = 0.25*min(ca=Bird 0.36000041, cb=flies, 0.9).
  => every flies value with conf >= 0.36000041 gives neg branch (0, 0.09000010240003688). Sam's bird-path MP (L118) used L117 (0.4362/0.4139).
  Canaries (fr_settled.py): CTVInversion L29/L46/L97(empty), negbr L93/L117: all MATCH.
Kernel check (out/s2t, dag edit of C nodes 3,11 bb only): static export bb = 0.98999624/0.18 (fact-only flies fold).
  With bb = settled 0.41012593/0.44086194 OR mid-search 0.43618263/0.41390751:
  Sam   0.96368337101843538 / 0.902011854694304   (chainer 0.9636833710184354 / 0.902011854694304)
  Pingu 0.49640488254968673 / 0.9475028689003524  (chainer identical)
Verdict: matched WITHOUT reproducing the search, because the result does not depend on the value once flies conf >= Bird conf.
Only the 2-child partial value (conf 0.35999863 < 0.36000041) would differ (neg conf 0.08999965684291676); Sam does not consume it.
Cost: kernel = one extra fold over derived (X (IntSet flies)) atoms (a cycle via Pingu; the result is value-insensitive here, so one pass suffices).
RETRACTED (10:34): "Sam's Not path exists only because of partial folds". The L29 inputs are COMPLETE Penguin/Bird folds.
