# flyingraven Sam: where the chainer's value comes from (trace6 = S1 traced lib + fold-commit println)
Run: pln-s2/trace6, examples/flyingraven.metta, out6/flyingraven.stdout (exit 0).
Canaries: 53 fold-commit lines (patched lib loaded); stdout minus fold-commit lines byte-identical to the unpatched run.
Search 1 = stdout L1-285 (Sam answer L285 = (0.9636833710184354, 0.902011854694304) = test expectation).
Search 2 = L286-470 (Pingu answer L470 = (0.49640488254968673, 0.9475028689003524)).

Flies fold (Inheritance $V0 (IntSet flies)), agg 25, search 1 commits: 1/6 c1e-6 -> 0.98999 c0.18 -> 0.5000018 c0.36 (L182)
-> 0.4361826302517573 c0.4139075084226797 (L229). No rejections in search 1.
Search 2 uses a fresh agg 32 seeded from the harvested cache: commits L337-L428 rejected (degrades?=true), L438
0.41013 c0.441 accepted.

Sam = merge(MP@L233, Not@L156), the only pair (of 108 cpu-out values in L1-285) whose k=800 revision gives Sam bit-exactly
(fr_sam6.py). Neighbouring MP snapshots L186/L199/L242 miss by ~1e-14.
- MP@L233 (0.9800985514777617, 0.9004930669973665) <- ImplicationCTV@L230, which consumed the FINAL search-1 flies commit
  (L229) and the Bird fold 0.98999 c0.36.
- Not@L156 (0.010003750727324512, 0.13477229115011571) <- MP@L153 (penguinsDoNotFly, fixed CTV) <- MP@L151 <- CTV from
  CTVInversion@L55 (Raven fold 0.98999 c0.18, Bird fold c0.36; no flies fold). This operand is an EARLY snapshot: later
  re-derivations of the same chain (e.g. L225/L227, Not = (0.010003750513194132, 0.1347723678712196)) are not merged.
S1 kernel (no Not): (0.98999624927280083, 0.90006320640002524) = MP chain only.

## Snapshot effect (k=800 revision of candidate operand pairs; target = chainer Sam)
| pair | result | vs chainer |
|---|---|---|
| MP@L233 + Not@L156 (chainer) | (0.9636833710184354, 0.902011854694304) | EXACT |
| MP@L233 + Not@L227 (latest Not) | (0.9636833603974205, 0.9020118556783177) | s -1.06e-8, c +9.84e-10 |
| MP@L242 (final MP) + Not@L227 | (0.9636833603974223, 0.9020118556783278) | s -1.06e-8, c +9.84e-10 |
| MP@L242 + Not@L156 | (0.9636833710184372, 0.9020118546943141) | s +1.8e-15, c +1.0e-14 |
=> A static "final value of every node" kernel would miss Sam by ~1e-8. To be bit-exact, it has to take the Not branch from the
FIRST completed derivation (L156, before the later Raven/Bird re-derivations) and the MP branch after the final flies commit (L229).
Which snapshot gets merged is decided by the agenda order (the merge consumes the proofs present when the total-implication
fold finishes), so matching it means reproducing the arrival order of proofs, not only the fold order.
