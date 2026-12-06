# PLN kernel: opt-in interval (Fréchet) And/Or for unknown dependence

Task t-2026-12-05-cettapack-sc-interval-andor. Default contract unchanged: bit-exact against PeTTaChainer pin b0e24f9.
The interval contract is a weaker, opt-in contract per pack (DECISIONS.md decision 4).

## Ops (bench/s1/kernel/tvi3.h, evaluated by pln_kernel3.c)

| op | meaning | strength interval |
|---|---|---|
| `I k ch..` | And fold | `[max(0, l1+l2-1), min(h1, h2)]` |
| `J k ch..` | Or fold | `[max(l1, l2), min(1, h1+h2)]` |
| `N ch P N` | CTV modus ponens | min/max of `p*a + n*(1-a)` over the 8 corners of the box `a x p x n` |
| `K 2 x e` | P(x given e) | `[max(0, (xl+el-1)/el), min(1, xh/el)]`; `el = 0` gives `[0, 1]` |

The interval a child contributes is its own `[lo, hi]` if it is an interval node, `[0, 1]` if its confidence is 0
(unknown), and otherwise the point `[s, s]`.

The confidence rule: the intervals carry only the uncertainty about dependence (and about c=0 inputs). The point and
confidence of `I`, `J` and `N` are those of the default ops `A`, `B` and `M`, computed by the same bit-exact formulas.
For `K`, the point is the midpoint and the confidence is `min(cx, ce)`. A child with 0 < c < 1 counts as a point:
its strength is taken as the marginal, and the confidence does not widen the interval. `lo` and `hi` are widened to
include the point, which absorbs rounding (for example `(1+b)-1 > b`).

The CLI kernel prints `Q qi node s c lo hi` for an interval node, and the old 4-field line otherwise. The in-process
evaluator (`pln_native.c`) parses `N` and evaluates all four ops, but its query API returns `(s, c)` only.

## The switch

A pack opts in with the top-level form `(cettapack-contract interval-andor)`. `export_kb3.py` then emits `I`, `J` and `N`
where it would emit `A`, `B` and `M` (connective folds, and/or rule bodies, rule MP). There is no other switch.
- Off: the exporter output (DAG and map), the CLI kernel output and the native evaluator's output are byte-identical
  to main c830219 on the 13 1a workloads plus w4 (evidence/iv-2026-12-05/flagoff/). The default ops never reach the
  new code: `iv_eval` is only the `default:` branch of the switch, and it leaves unknown letters as before.
- On: the points and confidences are unchanged on the same 14 files (flagon_points_13_w4.txt). Only `lo hi` is added.
  So router decisions, which read points, would not change either.
- The C in-process exporter of Phase 1a (cpx, `cettapack_pln_export_load`) does not read the flag. A flagged pack
  routed by 1a gets the bit-exact points; the intervals come from `export_kb3.py` + `pln_kernel3`.
- `K` is not emitted by the exporter. The ChainerGame adapter appends it for diagnosis queries.

## Where the intervals are sound but not sharp

Scored on ChainerGame unknown-dependence (s/m/l x seeds 1-3, 180 answers): sound 180/180. The mean width is 0.568,
against a mean sharp width of 0.272.
1. **Shared atoms through chains.** Each op sees only its children's intervals, not their joint. `Cold = And(Or(S, R), S)`
   is exactly `P(S) = 0.25` (a closed problem). The ops give `[0, 0.25]`: `Or` gives `[0.5, 0.75]`, then `And`
   with `S` gives `[0, 0.25]`. On the 50 closed problems the mean width is 0.785, where the sharp width is 0.
   Prediction overall: 0.329 against 0.256.
2. **Diagnosis (`K`).** `P(x given e)` uses only the marginals of `x` and `e`, not how `e` is built from `x`. When
   `e = Or(x, y)`, `P(x and e) = P(x)` exactly, but `K` assumes nothing. Diagnosis: 0.767 against 0.286.
3. **Confidence.** A point input with c < 1 counts as exact, so the soundness is relative to the stated strengths.
   In unidentified-stated, the base rate is counted from the labelled cases. At l seed 2, 7 of 46 intervals miss the
   exact value by that estimation error. The suite's stated-bounds control, which uses the same count, scores the same 0.85.
The default point (the independence product through the chain) is admissible on only 0.66 of the answers. The suite's
independent control is admissible on 1.00 but sound on 0.28. The interval mode keeps the default point.

## What a native exact tier would add (not built)

The sharp interval is a linear program over the 2^n joint worlds: the marginals are equality constraints, the rules
fix the derived atoms, and conditioning is a linear-fractional objective (Charnes-Cooper). The suite ships this as
certificates. A native tier would solve it per demanded subgraph, or enumerate it like master's event_graph.pl. It
would make points 1 and 2 sharp: closed problems become points, and diagnosis widths drop to the sharp ones. The cost
is exponential in the atoms that share a component (n <= 6 here, so 64 worlds). It needs an LP or enumeration step in
C, with exact rational arithmetic, to match the certificates. Whether to build it is Ben's decision.
