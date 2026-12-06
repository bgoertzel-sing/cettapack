# kernel/joint_bounds: joint-subgraph tier S4, no-completion bounds (t-2026-12-06-cettapack-jsg-s4-bounds)

## Summary

Asked: stage S4 of the joint-subgraph design as a standalone C primitive, the no-completion tier. It covers unknown branches by vertex enumeration and unknown dependence by a float LP whose optimal basis is re-checked in exact rationals. Can it return the sharp interval, sound and within 1e-9 of the exact answer, in microseconds rather than the prototype's Python-rational milliseconds?

Answer: yes. Everything is under kernel/joint_bounds/ on branch hive/t-2026-12-06-cettapack-jsg-s4-bounds, off cettapack main (c830219), with no code shared with kernel/joint.
- **Unknown dependence:** a C simplex on the Charnes-Cooper LP. Each end's optimal basis is then re-checked exactly, in C (`__int128` Bareiss) and in Python. Only an exact optimum is returned, rounded outward. A rejected basis would fall back to an exact simplex, but that never happened.
- **Unknown branches:** vertex enumeration over at most 10 free branches. The answer is multilinear in the branches, so the extremes over the box lie at vertices. Vertices where the evidence has zero mass can be skipped without loss. The report gives the proof, and the cases where vertices do not suffice (a branch used twice in a world, coupled branches).

Results:
- **500 seeded random cases:** the C interval is within 4.5e-16 (LP) and 9.1e-14 (vertex, the outward pad) of an independent rational oracle whose answers carry exact primal and dual certificates. It is never narrower. 0 basis re-checks failed out of 580. 10 infeasible cases are flagged by all paths. In 24 cases the independence point overcommits (the sharp interval straddles 1/2), and in 81 a point answer would be unsound.
- **Suite instances** (ChainerGame 75f1ca9, seeds 1-2, s/m/l): 120 unknown-dependence and 242 unidentified-stated instances, extracted as constraint files. With the C primitive answering, the suite's own harness scores sound 1.0, width_excess at most 1.4e-17 and overcommitted 0 on unknown-dependence; on unidentified-stated it scores bounds_sound 1.0 with excess at most 7.4e-15. The oracle reproduces the suite's certificate-checked bounds exactly.
- **Time per query, certified:** 2.0 / 4.3 / 18.7 µs median on the suite's s / m / l, against 3.9 / 10.6 / 94 ms for the rational LP. Random LP cases take 7.7 µs median and 66 µs max, against 14.5 ms and 364 ms. Vertex cases take 0.14 µs median and 42 µs max.

Slowest remaining step: the exact re-check, 10.3 of the 18.7 µs on the suite's l instances. The proposed replacement is a safe dual bound (Neumaier-Shcherbina) from the float tableau's duals in interval arithmetic, sound by weak duality, with the exact check only when it is inconclusive. S2 joins S4 through a world table: premise worlds plus constraint rows for the LP, and the S1 plan walked in Gray-code order over vertices for large unknown-branch chunks. Nothing outside kernel/joint_bounds/ changed. Branch local only: the deploy key has no write access.

## What was built (kernel/joint_bounds/, nothing else touched)

| file | role |
|---|---|
| jb.h | C API: `jb_lp`, `jb_lp_certify`, `jb_vertex` (no includes from kernel/joint or the rest of cettapack) |
| jb_lp.c | unknown dependence: Charnes-Cooper LP, dense two-phase simplex in doubles; exports row layout and both optimal bases |
| jb_exact.c | exact re-check of a jb_lp basis in C: integer rows, fraction-free Gauss-Jordan (Bareiss) in `__int128` with overflow checks; returns the exact optimum rounded outward, or declines |
| jb_vertex.c | unknown branches: 2^K vertex values by per-world Kronecker products in nonnegative arithmetic; outward pad from a rounding-error bound |
| jb.py | ctypes binding |
| recheck.py | exact re-check in Python, plus an exact two-phase simplex as the fallback when a basis is rejected or C declines |
| worldtable.py | network spec -> world table for `jb_vertex`; refuses a branch that enters a world twice |
| oracles/lp_exact.py | rational LP oracle: its own LP statement (inequality form), its own exact simplex; every answer carries a primal and a dual certificate, checked exactly |
| oracles/vertex_exact.py | rational vertex oracle: reads the network spec directly and enumerates assignments x vertices in Fractions; also checks random interior points |
| fixtures/randcases.py, fixtures/random_cases.jsonl | the 500 seeded cases (seeds 1-300 LP, 301-500 vertex) with oracle answers |
| suite/extract.py, fixtures/suite_cases.jsonl | suite instances as constraint files (ChainerGame 75f1ca9), and the suite's harness run on the C primitive |
| check.py, cert_adversarial.py, bench.py, bench_summary.py, jb_bench.c, bench.sh, s4_check.sh, tests/ | acceptance checks, timing, unit tests |
| out/ | logs of the runs reported here |

## Design

**Unknown dependence (`jb_lp`).** The input is W <= 64 worlds (up to 6 premises) as bitmasks, and constraints P(event | cond) in [lo, hi]; a marginal has cond = all worlds. The query is P(q | e). With y = p / P(e) (Charnes and Cooper), the sharp interval is the min and the max of sum_{q&e} y subject to sum_e y = 1, sum_{ev&cond} y - lo sum_cond y >= 0, hi sum_cond y - sum_{ev&cond} y >= 0, y >= 0. An equality row is used when lo = hi; rows with lo = 0 or hi = 1 are dropped. Phase I runs once per (constraints, evidence). Then each query runs min and max in phase II, warm-started from the previous basis. Pricing is Dantzig, switching to Bland after 50 degenerate pivots (the right-hand sides are mostly 0, so pivots are often degenerate). Zero artificials are driven out after phase I, and rows that cannot be driven out are marked redundant.

**Guarantee.** The float optimum is never returned as the answer. Each end's basis is re-checked exactly: x_B = B^-1 b >= 0, redundant rows hold, and every reduced cost c_j - u.A_j >= 0, with u solving B^T u = c_B. A basis that passes is optimal for the exact LP, so c_B x_B is the exact end. It is rounded outward (3 ulps), so the interval is sound and at most about 1e-15 wider. If the basis fails, or the C check overflows, the Python exact simplex solves that end. `jb_lp_certify` does this in C. Rows are scaled to integers, which changes neither x_B nor the reduced costs. Bareiss Gauss-Jordan keeps every entry a minor of the matrix, so for these sizes nothing comes near 2^127, and every product is overflow-checked anyway.

**Unknown branches (`jb_vertex`).** World w has weight c_w * prod_k f_k, with f_k one of 1, t_k, 1 - t_k and t_k a free branch in [lo_k, hi_k], K <= 10. The query is N(t)/D(t), with N and D summed over q&e and e.

*Why vertices suffice.* Each branch enters each world at most once, so N and D are multilinear. Fix all branches but t_k. Then N and D are linear in t_k, and the ratio (a + b t)/(c + d t) is monotone wherever D > 0. Moving t_k to the better end of its interval never makes the ratio worse. Repeating this for every k reaches a vertex, so the min and max over the box are attained at vertices. A vertex with D = 0 (no distribution there gives the evidence any mass) is skipped, and this costs nothing. Take an edge from a point with D > 0 to such a vertex. D vanishes at that end, and 0 <= N <= D, so N vanishes there too. Both are linear on the edge, so the ratio is constant along it, and the other end gives the same value. If D = 0 at every vertex, then D = 0 everywhere (it is multilinear and nonnegative), and the call reports evidence-impossible.

*Where vertices do not suffice.* (1) One branch entering a world twice, for example one rate shared by two nodes, gives t^2 terms. Then P(X1, not X2) = t(1 - t) peaks at t = 1/2, inside the box (tests/test_jb.py). `worldtable.build` refuses such input, and the C table format cannot express it. (2) Branches tied by a constraint (t_1 + t_2 <= 1) make the region a polytope rather than a box. Vertices of the polytope would then be needed, which means the LP route or a parametric one. (3) Second-order uncertainty (a Beta owner on a branch) is not an interval question at all. S3 handles it.

*Rounding.* All terms are nonnegative, so there is no cancellation. Each term is c_w times K factors, and each input may already carry one rounding. N and D are each within (2K + n_e + 1)u relative error, and the ratio is within twice that plus one division. The result is padded outward by 4x this bound. Callers pass the complements 1 - lo, 1 - hi when they have them exactly (worldtable.py does), so that 1 - t near 1 loses nothing.

## Where S2 joins S4

S2 grounding selects the subgraph and decides which case applies:
- **No stated dependence among some premises** (marginals, maybe a few conditionals, and And/Or/Not rules over them): S2 enumerates the premises' worlds (at most 6 premises, W <= 64), turns each rule into a world mask and each STV into a constraint row, and calls `jb_lp` + `jb_lp_certify`. The point that goes with the interval is the independence point (the recorded default), which S1 already computes under the independent-roots completion. suite/extract.py `lp_answer` does exactly this for the suite.
- **Unknown branches** (a CPT entry stated with confidence 0, e.g. (STV 0.5 0)): for a small chunk, S2 emits the world table (worldtable.py is the reference). For a large chunk the world table is too big. S2 should keep S1's junction-tree plan and walk the 2^K vertices in Gray-code order, so that each step is one `set_factor` edit + `run_dirty` (S1 measured about 1.5 µs per single-edit re-run), and apply jb_vertex's rules: skip D = 0 vertices, take min/max, pad by S1's error bound. The vertex argument above holds unchanged, since it uses only multilinearity.

The two directories share no code. The join is a world table (masks or factor rows) and an interval out.

## Results

**Acceptance 1, all fixtures against the rational oracle** (out/check_random.log, out/check_suite.log):

| fixtures | cases | queries | worst gap | narrower than oracle | basis re-checks failed |
|---|---|---|---|---|---|
| random LP (seeds 1-300: 150 point marginals, 84 interval marginals, 66 with conditionals; 290 feasible, 10 infeasible) | 300 | 290 | 4.5e-16 | 0 | 0 of 580 ends (C), 0 (Python) |
| random vertex (seeds 301-500, K = 1-10, up to 128 worlds; 46 with zero-evidence vertices) | 200 | 276 | 9.1e-14 (the outward pad) | 0 | n/a |
| suite unknown-dependence s/m/l, seeds 1-2 | 120 | 120 | 3.7e-16 | 0 | 0 of 240 |
| suite unidentified-stated s/m/l, seeds 1-2 | 242 | 242 | 6.5e-15 | 0 | n/a |

Every one of the 10 infeasible cases is flagged infeasible by C, by the re-check and by the oracle alike. Every oracle answer carries a primal and a dual certificate, both verified exactly. The 200 vertex cases also passed 3 random interior points each. Before the exact re-check, the raw float optimum is narrower than the exact one in 261 of 566 random queries, by at most 1.1e-14. That is why the float optimum is never the answer.

*Independence overcommits.* 24 random cases and 10 suite cases have a sharp interval that straddles 1/2 while the independence point lies on one side of it (the suite's "overcommitted"). In 81 random marginal-only cases the independence point is a point inside a sharp interval of positive width, so a point answer would be unsound. (On seed 1 the design measured the independence completion at sound 0.40 / 0.30 / 0.20 on s / m / l; I did not re-run that control.)

*C re-check against Python re-check* (out/cert_adversarial.log): 4,920 judgements, made on the C bases plus randomly mutated bases (a basic column swapped, a redundant-row marker flipped). The two agree on all of them: 1,609 accepted, 3,311 rejected, 0 declined for overflow. Every accepted basis gives the exact optimum, rounded outward.

**Acceptance 2, suite harness** (out/suite_summary.jsonl; the suite's own `run_game`, 20 rounds, answers from the C primitive):

| family | s1 | s2 | m1 | m2 | l1 | l2 |
|---|---|---|---|---|---|---|
| unknown-dependence: sound / width_excess / overcommitted | 1.0 / 2.8e-18 / 0 | 1.0 / 2.8e-18 / 0 | 1.0 / 2.8e-18 / 0 | 1.0 / 2.8e-18 / 0 | 1.0 / 1.4e-17 / 0 | 1.0 / 1.4e-17 / 0 |
| unidentified-stated: keys / bounds_sound / bounds_excess | 24 / 1.0 / 7.0e-15 | 24 / 1.0 / 6.9e-15 | 40 / 1.0 / 7.0e-15 | 44 / 1.0 / 7.0e-15 | 64 / 1.0 / 6.8e-15 | 46 / 1.0 / 7.4e-15 |

Measured directly against the suite's sharp intervals (check_suite.log), all 362 contain them, and the worst width excess is 9.8e-15. The oracle equals the suite's certificate-checked bounds exactly (identical Fractions) on all 120 unknown-dependence instances. On unidentified-stated it agrees with the suite's float bounds to 1.9e-16.

**Acceptance 3, per-query time** (out/bench.log, out/bench_groups.json; thread CPU time, median of 7 batches; load1 5.8-6.4). "Certified" means C solve plus the exact C re-check of both ends, which is the guaranteed answer.

| group | C solve median / max | C certified median / max | rational LP (Python) median / max | Python re-check median / max |
|---|---|---|---|---|
| suite unknown-dependence s (3 premises) | 0.44 / 0.75 µs | 2.0 / 2.3 µs | 3.9 / 5.2 ms | 0.60 / 0.82 ms |
| suite unknown-dependence m (4) | 1.1 / 2.0 µs | 4.3 / 5.3 µs | 10.6 / 18.7 ms | 1.1 / 1.3 ms |
| suite unknown-dependence l (6) | 8.4 / 13.5 µs | 18.7 / 24.0 µs | 94 / 137 ms | 3.9 / 4.4 ms |
| random LP (2-6 premises, up to 9 constraints) | 1.8 / 24.9 µs | 7.7 / 65.7 µs | 14.5 / 364 ms | 1.8 / 139 ms |
| random vertex (K <= 10) | 0.14 / 41.6 µs | (pad built in) | rational vertex 0.78 / 431 ms | |
| suite unidentified-stated (K = 1) | 0.04 / 0.08 µs | | rational vertex 0.06 / 0.27 ms | |

On the suite's l instances the guaranteed answer is about 5,000 times faster than the rational LP (18.7 µs vs 94 ms). The design's prototype took 80 ms per query there.

## Slowest remaining step and a faster replacement (acceptance 5)

The slowest step is the exact re-check on the guaranteed path. On the suite's l instances it takes 10.3 of the 18.7 µs (solve 8.4 µs), and the slowest random case takes 66 µs certified, while no random solve takes more than 25 µs. It runs two fraction-free eliminations in `__int128` (one for x_B, one for the duals) and then computes every reduced cost in `__int128`.

Proposed replacement, with the guarantee kept: a **safe dual bound** in the style of Neumaier and Shcherbina (2004), with the exact check as its fallback.
- The float duals are already in the final tableau: u_r = -(objective row under artificial column r).
- Enclose each exact coefficient (e - lo·c, with lo rational) in a two-double interval, and compute the reduced costs r_j = c_j - u.A_j in interval arithmetic.
- If every column with no upper bound (worlds outside e, and the surplus columns) has r_j >= 0 for certain, weak duality gives a rigorous lower bound: min >= u_0 + sum over worlds w in e of min(0, r_w), using y_w <= 1 for those worlds. The upper end works the same way with -c.
- This is about one m x n interval matrix-vector product, well under a microsecond here. The int128 check runs only when the bound is inconclusive or falls more than 1e-12 below the float optimum.

Soundness still comes from weak duality on the exact data, so it holds even with inexact duals; sharpness is checked against the float optimum. Under S5's shape cache there is a second, complementary saving: a query with the same constraint shape and new numbers first tries the previous optimal basis. If the basis certifies, there is no simplex at all and the cost is the check alone.

For vertices, the slowest case (K = 10, 128 worlds, 42 µs) is the 2^K x W Kronecker sum. The faster replacement keeps the vertex argument. Where the sign of dr/dt_k is provably constant over the box (an interval check on the linear-fractional coefficients), t_k is fixed at its better end, which halves the vertex set for each such k. On large chunks, the S2 route above (S1 plan + Gray-code `run_dirty`) replaces the world table altogether.

## Acceptance 4: how checked

`git diff --name-only c830219a04c0..HEAD` lists only kernel/joint_bounds/*, and no file outside the directory references it. The base has no kernel/ directory, and the C sources include only jb.h and libc headers. The fixtures come from seeds and from the suite (ChainerGame 75f1ca9). A grep of the directory for the note's printed values and vocabulary finds nothing.

## Reproduce

    cd kernel/joint_bounds && make                    # build/libjb.so, build/jb_bench
    python3 make_fixtures.py                          # fixtures/random_cases.jsonl (500 seeds + oracle answers)
    CGB_SRC=<ChainerGame 75f1ca9>/src ./s4_check.sh   # suite extraction + harness, checks, adversarial cert check, unit tests -> out/
    ./bench.sh <dir> fixtures/random_cases.jsonl fixtures/suite_cases.jsonl

## Limits

- **LP size:** up to 6 premises (64 worlds) and 31 constraints. These caps come from fixed array sizes, which the order's 2^6 fits. Beyond that the dense simplex is the wrong tool (use column generation, or S2 decomposing by premise clusters).
- **Pure-C answers need exact input:** a pure-C caller must supply the bounds as rationals with numerator and denominator below 2^62 for `jb_lp_certify`. If C declines (overflow, or a layout that does not fit the exact data), the Python exact simplex answers. That never happened on any fixture.
- **Vertex inputs:** the guarantee in `jb_vertex` is relative to its double inputs (each assumed within one rounding of the exact value). worldtable.py builds them from exact Fractions. A caller whose c_w carries larger error must widen by that error.
- **The point in Bounded:** this is computed by the caller (the independence point for unknown dependence, the midpoint for unidentified-stated in the harness run). The primitive returns only [lo, hi].
