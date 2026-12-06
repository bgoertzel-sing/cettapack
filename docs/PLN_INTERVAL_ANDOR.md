# PLN kernel: opt-in interval (Fréchet) And/Or for unknown dependence

Tasks t-2026-12-05-cettapack-sc-interval-andor and t-2026-12-06-cettapack-interval-followups (sound through every
op, outward rounding). Default contract unchanged: bit-exact against PeTTaChainer pin b0e24f9.
The interval contract is a weaker, opt-in contract per pack (DECISIONS.md decision 4).

## Ops (bench/s1/kernel/tvi3.h, evaluated by pln_kernel3.c)

| op | meaning | strength interval |
|---|---|---|
| `I k ch..` | And fold | `[max(0, l1+l2-1), min(h1, h2)]` |
| `J k ch..` | Or fold | `[max(l1, l2), min(1, h1+h2)]` |
| `N ch P N` | CTV modus ponens | min/max of `p*a + n*(1-a)` over the corners of the box `a x p x n` (a degenerate side once) |
| `K 2 x e` | P(x given e) | `[max(0, (xl+el-1)/el), min(1, xh/el)]`; `el = 0` gives `[0, 1]` |

Every endpoint is rounded outward (see "Rounding" below). The point and confidence of `I`, `J` and `N` are those of the
default ops `A`, `B` and `M`, computed by the same bit-exact formulas. For `K`, the point is the midpoint and the
confidence is `min(cx, ce)`. A child with 0 < c < 1 counts as a point: its strength is taken as the marginal, and the
confidence does not widen the interval. `lo` and `hi` are widened to include the point and clipped to [0, 1].

## The interval of a child, for every op (t-2026-12-06-cettapack-interval-followups)

An interval op asks each child for an enclosure of its strength (`iv_of` in tvi3.h). Before this task a child computed by
any op other than I, J, N, K counted as the point [s, s], which is unsound when that op sits over interval ops (review
finding 1: `And(a, b)` through an R node, then And with a, gave [0.125, 0.375] where the true range is [0.25, 0.5]).
Now every op has an enclosure. It is computed lazily, memoized per node, and only when an interval op (or a query whose
subgraph contains one) asks for it, so the default path never runs it.

| child op | enclosure | why it is sound |
|---|---|---|
| `L` | [s, s]; c = 0: [0, 1] | the stated marginal (c = 0: unknown) |
| empty node | [0, 1] | no derivation: nothing is known |
| `I`, `J`, `N`, `K` | its own interval | below |
| `A` | Fréchet And of the children, as `I` | the Fréchet bounds hold for any dependence |
| `B`, `O` | Fréchet Or, as `J` (`O` folds from [0, 0], the empty disjunction) | same |
| `G` | [1 - hi, 1 - lo] | complement, exact |
| `M`, `C`, `V`, `W` | as `N`: min/max of p*a + n*(1-a) over the corners, with the branch TVs these ops use (`C`: IMPLCTV; `V`, `W`: INV); a branch with c = 0 (or s outside [0, 1]) is [0, 1] | total probability, multilinear in (a, p, n), so the extremes are at the corners |
| `R` | the revision fold applied to the lo ends and to the hi ends, with MERGE's weights | MERGE's strength is a weighted mean whose weights depend only on the confidences, so it is nondecreasing in each strength. If the children denote the same event, its value is in every child's interval, hence in their weighted mean of intervals as well |
| `X` | the interval of the child it selects (highest confidence, first wins) | X's value is that child's value |
| `P` | [f(el, dh), f(eh, dl)], f(e, d) = clip((e - d)/(1 - d)), f(e, 1) = 0 | OrProjection is nondecreasing in e and nonincreasing in d (for e <= 1); the d = 1 case gives 0, which the lower end covers |
| other letters | [0, 1] | nothing assumed |

These are choices per op (propagating where a monotone or multilinear rule exists, never the [0, 1] fallback for a known
op). A number used as an event by an interval op (R, X, P or K under I, J, N) is treated by I, J and N as an event with
that probability and unknown dependence on everything else. That is the widest reading. If R is read as the same event
as its child, the range is narrower, so the interval still contains it (the reviewer's demo: [0, 0.5] contains [0.25, 0.5]).

A query whose node is not an interval op but whose subgraph contains one (for example an R over two I derivations of
the queried atom) now prints `Q qi node s c lo hi` with this enclosure. Before, it printed a point only. On the 14 flag-on
workload files this adds interval answers in 5 files (deductionrevision 0 -> 2, direct 1 -> 3, existential_residual
1 -> 5, machine_failure_inversion 2 -> 3, s0_w2_wmtm 0 -> 7). The points are unchanged.

## Rounding (review finding 4)

Every endpoint is rounded outward at every op: lo down, hi up. tvi3.h does it with error-free transforms, not by
changing the FPU rounding mode. A sum is computed with TwoSum, which gives the exact error. A product or quotient has its
exact residual from `fma`. If the error points the wrong way, the result moves one ulp with `nextafter`. So an
exact result stays exact (I(0.75, 0.5) is exactly [0.25, 0.5]), and an inexact one is enclosed: P(x | e) with x = 1/2 and
e = 3/4 gives hi = 0.6666666666666667, one ulp above 2/3, where it was 0.6666666666666666, below 2/3. The And lower end
`a + b - 1` is rounded once (TwoSum, then an exact `s - 1` by Sterbenz), because rounding `a + b` down and then
subtracting 1 loses the exact result (I(1, 0.6) would give 0.5999999999999999). A plain `nextafter` after a
round-to-nearest result is not enough here: `a + b - 1` can cancel, and its error can then be many ulps of the result.
This needs IEEE double arithmetic in round-to-nearest. Do not build with `-ffast-math` (it would break TwoSum). The kernel
builds with `gcc -O2 ... -lm` as before.

## Where soundness holds

Every `lo hi` that `pln_kernel3` prints contains every value of that node's strength in every model where:
1. each `L` with c > 0 has exactly its stated strength (the double in the DAG), and each `L` with c = 0 has any strength;
2. each rule node (`M N C V W`) is an event B with P(B | premise) = p and P(B | not premise) = n, for each branch whose
   confidence is > 0 (and 0 <= s <= 1). Other branches are free. For `C V W`, p and n are the constants that IMPLCTV/INV compute
   from the node's parameters;
3. `A I` are conjunctions, `B J O` disjunctions, `G` the complement, with any dependence among all the events;
4. `R X P K` are the functions above of their children's values (`K`: P(x and e)/P(e), where P(e) > 0), and a number used
   as an event is any event with that probability. An empty child is any event.
This holds for any DAG the CLI kernel reads, in any mix of ops, and without a tolerance: compare the printed doubles as
exact rationals. It does not cover:
- the uncertainty of an input with 0 < c < 1: the interval is relative to the stated strengths (unidentified-stated, below);
- the in-process evaluator `pln_native.c`: it computes the same intervals, but its query API returns (s, c) only;
- the Phase 1a C exporter (cpx): it ignores the flag (see "The switch").

Evidence (evidence/iv-2026-12-06/):
- `random/new_2000.log`: 2,000 random DAGs (2-4 leaves, 3-6 ops drawn from I J N K and R O P X G C V W A B M, shared
  children, c = 0 inputs, empty V/W). They have 1,756 edges where an interval op has a non-interval child. Each printed
  interval (6,067) is checked against `bench/iv/exact_oracle.py`. The oracle is an exact LP in rationals over the
  enumerated joint worlds of the base events (atoms, rule events, numbers used as events). It never reads lo/hi. Result:
  0 unsound, 0 errors. For 5,801 intervals the range is exact. The mean width is 0.3208, against a mean sharp width of
  0.2299, and the kernel equals the sharp range on 2,625. The other 266 intervals sit below a P that another op consumes.
  For those the oracle solves a grid of fixed P values and re-checks each optimum as a real model. This gives an inner
  range (width 0.1581, kernel 0.2317): still exact, but a lower bound on the sharp width.
- `random/main_041443c_2000.log`: the same 2,000 DAGs on main: 1,263 unsound (401 by more than 1e-12, 862 by
  rounding only), and the reviewer's demo reproduces [0.125, 0.375]. So the oracle detects both findings.
- `credal/`: ChainerGame unknown-dependence, s/m/l x seeds 1-3, 180 answers. The suite's own scorer gives sound 1.0 on
  every run. Rescored exactly against the certificates (`bench/iv/exact_score_credal.py`, no tolerance): 180/180 after,
  164/180 before (main; the 16 misses are the 1/3 and 2/3 upper ends). The mean width is 0.567593 both before and
  after, against a sharp width of 0.2722. No endpoint moves by more than 1.11e-16.
- `flagoff/`: flag off, the exporter output (DAG and map), the CLI kernel output and the native evaluator output are
  byte-identical to main 041443c and to c830219 on the 13 workloads plus w4 (14/14 each); flag on, the points are
  unchanged on all 14.
- `timing/`: the slowest added step is the outward-rounded MP corner rule of `N` (and of M/C/V/W under an interval
  op). On a 200k-node N chain it takes 149 ms against 127 ms on main, about 0.1 us per N node; I, J and R chains add
  2-5%. The 14 workload files show no measurable change (all runs are about 0.4-1.9 ms, dominated by process start).
  The flag-off path runs no new code.

## Where the intervals are sound but not sharp
The CLI kernel prints `Q qi node s c lo hi` for an interval node, and the old 4-field line otherwise. The in-process
evaluator (`pln_native.c`) parses `N` and evaluates all four ops, but its query API returns `(s, c)` only.

## The switch

A pack opts in with the top-level form `(cettapack-contract interval-andor)`. `export_kb3.py` then emits `I`, `J` and `N`
where it would emit `A`, `B` and `M` (connective folds, and/or rule bodies, rule MP). There is no other switch.
- Off: the exporter output (DAG and map), the CLI kernel output and the native evaluator's output are byte-identical
  to main c830219 on the 13 1a workloads plus w4 (evidence/iv-2026-12-05/flagoff/). The default ops never reach the
  new code: `iv_eval` is only the `default:` branch of the switch, and it leaves unknown letters as before.
- On: the points and confidences are unchanged on the same 14 files (flagon_points_13_w4.txt). Only `lo hi` is added
  (also to queries over a non-interval node whose subgraph has an interval op, since the follow-ups task).
  So router decisions, which read points, would not change either.
- The C in-process exporter of Phase 1a (cpx, `cettapack_pln_export_load`) does not read the flag. A flagged pack
  routed by 1a gets the bit-exact points; the intervals come from `export_kb3.py` + `pln_kernel3`.
- `K` is not emitted by the exporter. The ChainerGame adapter appends it for diagnosis queries.

Scored on ChainerGame unknown-dependence (s/m/l x seeds 1-3, 180 answers): sound 180/180 (exactly, since the
outward rounding). The mean width is 0.568,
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
