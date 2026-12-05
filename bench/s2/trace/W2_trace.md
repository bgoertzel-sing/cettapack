# w2 (s0_w2_wmtm) Q1/Q4: where the chainer's values come from (trace6)
Run: out6/w2.stdout (exit 0, 80 fold-commit lines; stdout minus trace lines sha256 bbda4ea366d139f0... = S1 w2 reference).
Queries L79-105 of the example = 14 collapse queries -> answers L971-984 (Q0-Q13).
Q1 (Inheritance e_savings c_soil)    chainer = (0.9999705729689781, 0.001584014126279703)   [L972]
Q4 (Inheritance e_resets c_tower) via inh_promoted chain = (0.9999856707680543, 0.0016164172995856547) [L975]

## Mechanism
- c_soil fold (agg 83, commit L61) and c_promoted fold (agg 85, commit L19) are committed ONCE, pid (), with
  BaseRateEvidence 0.0 0.0 (no child folded) merged with the concept prior -> (0.015625, 1.0e-06) = (1/64, 1e-6).
  They are never refined within query budget 100 (refinement children run at 0.25*score and are never popped).
- Yet both have KB evidence: c_soil <- inh_telescope, inh_worm; c_promoted <- inh_timing, inh_tracking (all STV 1.0 0.9).
- c_tower IS refined: commit (0.9999676260323698, 0.029509138575679505).

## Static model (bit-exact on c_tower)
child mass = (1/n_subj) * 1.0 * c, n_subj = 61 inheritance subjects (no universe size set);
WeightedBaseRateTv = (wsum/msum, min(1, msum)); then BaseRateWithPriorFormula = mergetvs(prior (1/64, 1e-6), ev), k=800.
c_tower: 2 direct children (1.0, 0.9) -> ev (1.0, 0.029508196721311476) -> merged (0.9999676260323698, 0.029509138575679505)
= chainer commit, EXACT. c_soil and c_promoted have the same structure, so fully refined they would also be
(0.9999676260323698, 0.029509138575679505), not (1/64, 1e-6).
=> w2 Q1/Q4 are search/budget dependent: the chainer answer consumed the UNREFINED prior; a static fixpoint kernel
consumes the refined fold. Both values per query: see table below.

## Both values per affected query (replay: w2_q1_replay.py, PeTTaChainer tv_formulas transcribed)
Canary: replay with the chainer's consumed c_soil (1/64, 1e-6) reproduces stdout L63 and L65 bit-exactly.
| query | chainer (unrefined prior consumed) | static kernel (refined fold) | diff |
|---|---|---|---|
| Q1 e_savings->c_soil | (0.9999705729689781, 0.001584014126279703) | (0.9999855063288536, 0.003309415667589288) | s +1.49e-5, c +1.73e-3 |
The refined fold enters only through ImplicationCTV's negative branch: neg goes from (0.0, 2.5e-7) to
(0.5074708306281834, 0.00368876726753919).

## Both values, Q1 (script: w2_q1_replay.py, last step ImplCTV L62 -> MP L64 of out6/w2.stdout)
Canary: with the consumed c_soil prior (1/64, 1e-6) the replay reproduces L65 BIT-EXACT (0.9999705729689781, 0.001584014126279703).
| Q1 e_savings->c_soil | chainer (as-searched, unrefined fold) | (0.9999705729689781, 0.001584014126279703) |
| Q1 e_savings->c_soil | static kernel (refined fold 0.9999676260323698/0.029509138575679505) | (0.9999855063288536, 0.003309415667589288) |
diff s=+1.49e-05, c=+1.73e-03 (matches S1 doc 2.5 'diff 1.7e-3'). Only the negative branch of the last ImplicationCTV changes:
neg (0.0, 2.5e-07) -> (0.5074708306281834, 0.00368876726753919).
| Q4 e_resets->c_tower | (0.9999856707680543, 0.0016164172995856547) | (0.9999856707680543, 0.001616356137434517) | s 0, c -6.12e-8 |
Q4 replay (w2_q4_replay.py): c_promoted enters twice (b of ImplCTV@L156, a of ImplCTV@L160); canary with (1/64, 1e-6)
reproduces L159 and L163 bit-exactly. Intermediate L159 changes from (0.5643, 0.8994997074047136) to
(0.9999856707680543, 0.0016164201595296607) under the refined fold.
Both diffs agree with S1 doc 2.5 (Q1 ~1.7e-3, Q4 ~6e-8).
