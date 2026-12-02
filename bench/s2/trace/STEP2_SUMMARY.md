# Step 2 (c): search-dependent base rates - summary (details: MECHANISM.md, SAM_flyingraven.md, BRAG_trace.md, W2_trace.md)
All traces: pln-s2/trace6 = S1 traced lib (image-s1tr) + one fold-commit println (backward_chainer L1755).
Canaries per run: fold-commit lines present; stdout minus trace lines identical to the untraced reference
(flyingraven: vs unpatched run; brag: vs S1 chainer r1; w2: sha256 bbda4ea3 = S1 w2 ref).

## Classification
| case | search-dependent? | why |
|---|---|---|
| brag (6 accepted? queries) | NO | root answers use the final <X>ProbePaysOff fold of each query; static fold in KB order (direct fact first, then rule children in insertion order) is bit-exact; other orders miss by 1e-16 |
| w2 Q1, Q4 | YES (budget) | c_soil / c_promoted folds committed once at the unrefined prior (1/64, 1e-6) and never refined within query budget 100, although each has 2 KB subjects |
| flyingraven Sam | YES (arrival order) | merge takes an EARLY Not snapshot (L156) and an MP after the final flies commit (L229) |

## Both values per affected query
| query | chainer | static kernel (final/refined values) | diff |
|---|---|---|---|
| w2 Q1 | (0.9999705729689781, 0.001584014126279703) | (0.9999855063288536, 0.003309415667589288) | s +1.49e-5, c +1.73e-3 |
| w2 Q4 | (0.9999856707680543, 0.0016164172995856547) | (0.9999856707680543, 0.001616356137434517) | s 0, c -6.12e-8 |
| flyingraven Sam | (0.9636833710184354, 0.902011854694304) | (0.9636833603974223, 0.9020118556783278) (final MP + final Not) | s -1.06e-8, c +9.84e-10 |
Replays (w2_q1_replay.py, w2_q4_replay.py, fr_sam6.py) reproduce the chainer values bit-exactly from the consumed inputs.

## What matching would cost
1. brag: cheap. Fold children in KB order (direct facts first, then rule children by insertion order). Kernel change only.
2. w2 Q1/Q4: needs to know WHICH folds are refined before the consumer fires within a step budget. That is a property
   of the agenda (priority heap, refinement at 0.25*score, budget N steps, cache seeding from the previous query's
   harvest), not of the KB. Matching = re-implementing the chainer's scheduler (priorities + budget + harvest) in the
   kernel, i.e. reproducing the search order (formulas stay static).
3. flyingraven Sam: needs the arrival order of individual proof snapshots into a merge (which re-derivation is
   present when the total-implication fold finishes). Matching = replaying the full agenda, i.e. reproducing the search.
=> (2) and (3) cannot be matched without reproducing the search schedule. Per the order, no tolerance is chosen here;
the design question (match the chainer's order, or define a different equivalence, e.g. "fully refined fixpoint")
goes to andy and Ben through cos.
