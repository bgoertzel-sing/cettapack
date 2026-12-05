# w3 (s0_w3_benchgen): which formulas consume the 286 base-rate folds (closes S1 open item)
Source: S1 traced stdout pln-s1/out/s1tr5/w3-benchgen/s0_w3_benchgen.r1.stdout (trace v4/v5; w3 gate SAME as ref 3afdbd24).
Script: w3_fold_consumers3.py (final). Each cpu-fire argument whose text equals an earlier fold-fire value
('(STV s c)' or 'no-evidence') is attributed to the MOST RECENT such fold-fire. v1 (any-earlier value match) and v2
(adjacency only) are kept as cross-checks. v2 undercounts because one fold value is reused by several later firings
(e.g. L350 is consumed at L352/L354/L356).

fold-fire: 286, all of finish kind base-rate. 200 are no-evidence (no child), 86 carry an STV.
Consumed: 261. Never consumed: 25 (superseded refinement snapshots, e.g. L343-L349 replaced by L350 before any
consumer fires; one no-evidence at L595).

| consumer formula | arg slot | value kind | arg occurrences |
|---|---|---|---|
| ImplicationCTVFormula | 0 (antecedent base rate) | no-evidence | 199 |
| ImplicationCTVFormula | 0 (antecedent base rate) | STV | 53 |
| ImplicationCTVFormula | 1 (consequent base rate) | STV | 252 |
| CTVInversionFormula | 0 | no-evidence | 199 |
| CTVInversionFormula | 1 | STV | 199 |
No base-rate fold reaches CTVModusPonensFormula or AndFormula directly. They see fold values only through the CTV
produced by ImplicationCTV / CTVInversion.
=> The w3 folds are inputs only to the two CTV-building formulas: the negative-branch heuristic of ImplicationCTV
and the inversion. In w3 every rule has neg CTV (0.0 1.0) and every fold has s=1.0, so the kernel's static
final-fold values give the same answers (w3 3/3 bit-exact in S1).
Caveat: the attribution is by value text, so a fact with the same STV text as a fold would be counted too. The
w3 facts have distinct confidences, so the risk is low but not ruled out.
