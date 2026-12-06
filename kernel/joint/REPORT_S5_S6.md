# cettapack joint tier S5 + S6: cache / incremental update, router / budget, S4 bounds wired in

Supersedes: t-2026-12-06-cettapack-jsg-s3-owners
Supersedes: t-2026-12-06-cettapack-jsg-s4-bounds

## Summary

The order asked for S5 and S6 of the joint-subgraph design on top of S3 with S4 merged in. S5 is the cache and incremental update: a slot map with an O(1) touch test, value edits that re-run only dirty ops, version slots, and a per-case component index. S6 is the router and budget: work and table caps at plan time, and a route-tagged DECLINE above them. The suite adapter now also sends cases with no completion (unknown dependence, unknown branches) to the S4 primitives and answers Bounded. All of this is built and committed on hive/t-2026-12-06-cettapack-jsg-s5-s6. Every check the order lists passes except one cell, explained below.

- Incremental equals full replan. On 1,000 random edit sequences (10,000 edits, 29,425 answers) the worst difference is 0, below the 1e-12 tolerance. On the device example (M=1,000) one observation flip re-runs 12 of 1,101 ops (14 of 1,103 with the pair readout), and the result is bit-identical to a fresh plan.
- Budget: a 20x20 grid is declined (budget-table) in 0.69 ms of planner CPU, under the 1 ms target.
- The 56 suite games give byte-identical beliefs to S3. All 3.2 families are answered, w10 included: no declines, coverage 1.0.
- Pin fixtures: the 21 master (S, V) graphs (fixtures/joint/master_sv, s3_check) are unchanged.
- Lures 1,000x, warm: 1,557 -> 40 µs per query with the index. Treewidth w10 warm: 124 -> 12 µs (dirty-op runs).
- Unknown dependence, s/m/l on both seeds: sound 1.0, width_excess ≤ 1.4e-17, overcommitted 0.
- Unidentified-stated: bounds_sound is 1.0 on s and m for both seeds and on l seed 1. **l seed 2 scores 0.848.** All 7 misses are one key, IfUntreated y2. Its interval is sharp for the Tendency x2 rate learned from labels (60/220 = 0.27), but the world's natural uptake is 0.38. This is the learning gap, not a routing error. The design ran this family at s and m only.

The slowest step now is the cold (first-ask) build of a case's component index in lures l: 3.4 ms per query, because the case's 6,000 fact lines are split in Python. The fix is named below; I did not build it.

Open for a decision:
- **Rate uncertainty in Bounded (Ben).** Should the S4 route widen intervals by the root rates' learning uncertainty? That would make unidentified-stated l s2 sound, at a positive width excess everywhere else. The design said not to widen, and I followed that.
- **Not pushed.** The branch is local in /hive/protomega2/work/cettapack, because the deploy key cannot push to cettapack.

## Branch and commits

Branch hive/t-2026-12-06-cettapack-jsg-s5-s6 = abc5fca (S3) + merge of e1310fd (S4, kernel/joint_bounds/) in 644101a, then:
- 32be27c: S6 budget in jsg.c / jsg.py / pln.py; early table exit in the min-fill order; batch factor add;
- d56c0b5: S6 unit tests in tests/test_jsg.py. A second lane of this session made this commit, then yielded. It also checked that the elimination order, plan stats and answers are byte-identical to the S3 tree on 304 models in 2 configurations;
- c8e4be0: S5 per-case index, version slots, dirty-op value edits, slot map; s56_check.py edits/device;
- 3fe6be8: S4 route (bounds_route.py), Bounded in the adapter, factor-id bound checks, tests/test_s56.py, suite runs;
- 02668f8 onward: this report, the logs in out/s56/ and report-only edits (the branch head hash is given in the hive result).

Changed paths are only under kernel/joint/. kernel/joint_bounds/ is used unchanged; its build/ is a local make.

## What was built

| file | what |
|---|---|
| jsg.c / jsg.h | `jsg_set_budget(max_work, max_table)` and `jsg_last_error_kind()`. Over-budget plans are refused before any op or arena is allocated. A clique above the table cap stops the elimination order at the step that forms it, and the work cap is checked once ops are built. Also: `jsg_model_add_factors` (batch), `jsg_factor_slot` / `jsg_obs_slot` (the O(1) slot map), bound checks on factor ids. Min-fill now uses one ascending pass over the alive set and in-place fill updates for common neighbours. These are the same values and the same order, faster. |
| jsg.py | `Plan(model, budget=(W, T))` raises `BudgetError(kind)`; `factor_slot(fid)` -> ("arena", off, size), ("view", size), ("const",) or None; `obs_slot(i)`. |
| pln.py | S6: `Kernel(budget=(1e7, 2^22))`, and queries of a refused shape are declined as budget-table or budget-work. S5: `_CaseIndex` per case, version slots, dirty-op runs (`Kernel(incremental=True)`), and the S4 route hook (`Kernel(bounds=True)`). |
| bounds_route.py | Route to kernel/joint_bounds: the LP for unknown dependence (`jb.lp`, exact `recheck.certify`) and the vertex primitive for c=0 branches (`jb.vertex`, exact complements passed). |
| jsg_backend.py | `("bounded", p, lo, hi, route)` -> `supplynet.game.Bounded(p, lo, hi)`; summary counts `bounded`. |
| s56_check.py | `edits [N]`, `device`, `grid` (logs in out/s56/). |
| run_s4route.sh, s4route_table.py | unknown-dependence and unidentified-stated through the suite's CLI; out/s56/s4route/. |
| tests/test_s56.py | budget, slot map, device dirty ops, edit sequences, case index append and rebuild, Fréchet And/Or and unknown-branch known answers. |

## S5: cache and incremental update

- **Slot map / touch test.** `jsg_factor_slot(fid)` returns the arena range of a factor's reduced region, or tells you it is a view read in place from the plan-owned table, or that evidence reduced it to a constant (it then moves only P(E) and impossibility). `jsg_obs_slot(i)` returns how many reduce entries an observation edit marks dirty. Both are array lookups, O(1); measured 0.9 µs per call through ctypes.
- **Value edits = dirty ops only.** A shape's plan remembers the last observation vector it ran. The next ask on the same shape calls `set_obs` only for the changed slots and `set_factor` only for changed rates or likelihoods, then `run_dirty`. The first run of a plan is a full run.
- **Structural edits = new shape key + replan.** An added or dropped fact, or a new rule set, changes the front key. A replan costs ms, and is still only one plan per shape.
- **Version slots.** A root-rate slot is stamped with its pattern's count version (bumped by `tell` only when a count changes) and the asked case's own label, so an unchanged rate costs two dict lookups and no edit. Shared-owner (quadrature) slots work the same way. A fact slot stores its last likelihood and is edited only when the value changes. Rule values are fixed per rule-set version: a rule edit is a new version, hence new keys.
- **Per-case component index (incremental).** The S3 report named this; it is now built. Each case's fact lines are split once into {template component: [(position, line)]}, with each component's hard evidence and guard signature. Query-free components keep their guard verdict on the index (open / bad), so a query touches only its own components' lines and the verdicts still open. The index is reused when the same list is asked again (identity), extended when the list only grew (prefix check, O(n) at C speed), and rebuilt otherwise. It is kept for the rule-set version, up to 64 recent cases. The lines passed to the S2 path are in text order, so answers are unchanged.

| check | result | log |
|---|---|---|
| 1,000 random edit sequences (randpln seeds 1-1000; 10 edits each: 2,680 obs flips, 2,264 soft edits, 1,688 label batches, 1,645 adds, 1,723 drops), incremental kernel vs a fresh kernel after every edit | worst 0, fails 0 (tol 1e-12); 52,389 dirty ops over 9,596 evaluations | out/s56/edits.log |
| device M=1,000, flip of Y_500 | 12 of 1,101 ops (14 of 1,103 with the pair readout); max \|incr - fresh\| 0; 8.8 µs per edit+run_dirty through ctypes (the C bench measured 1.5 µs in S1) | out/s56/device.log |
| 56 suite games, beliefs dump vs S3 (out/beliefs_s3), after each stage: S6+index, +dirty runs, +S4 route | identical, 56 of 56, all three times | (dumps in work/tmp/s56, not committed) |
| unit tests | 34 of 34 OK (S1 + S2/S3 + S6 budget + test_s56) | out/s56/unittest.log |
| S1 checks (random, incremental, device) | PASS, the same as S3 | out/s56/s1_check.log |

Lures and treewidth, thread CPU per query (bench_s2.py, seed 1, 20 rounds, median; the S3 tree abc5fca vs this branch, same host, load1 5.4-6.7):

| cell | cold before | cold after | warm before | warm after |
|---|---|---|---|---|
| lures l (1,000x) | 2,798 µs | 3,570 µs | 1,557 µs | **40 µs** |
| lures m (100x) | 698 µs | 767 µs | 161 µs | 32 µs |
| treewidth w10 | 781 µs | 731 µs | 124 µs | **12 µs** |

Warm is the same round asked again. Lures goes through the index; w10 is faster from dirty-op runs plus rate slots. Cold lures got slower (+28% on l, measured at a load1 1.3 higher). The cold path now builds the index, which keeps per-component line lists, where S3 kept a plain keep/skip split.

**Slowest step and its fix.** The slowest step is the cold index build in lures l: relevance is 3.4 ms of the 3.6 ms per query, all of it Python `str.split` over the case's 6,000 fact lines, once per new case. The fix: index facts when they arrive, not when first asked. The adapter would hand each observation's facts to `Kernel.observe(case, lines)` once per period. The flat form would be tokenized by one compiled regex over the joined block, at C speed, instead of per-line `split` plus Python branching. Expected cost is a few hundred µs per case, off the query path. Not built.

## S6: router and budget

At plan time the planner computes the largest clique table and work = Σ over ops of |C|·(in(C)+1), the same counter the S1 stats report. With the default budget (pln.BUDGET_WORK = 10^7, BUDGET_TABLE = 2^22) a shape over either cap is refused before its arena is allocated. Every query in its live components is answered `("decline", "budget-table" | "budget-work", detail)`, so the route is tagged and the caller falls back to the chainer, rule by rule. A table overflow is caught inside the elimination order, at the step that forms the clique. The work cap is checked after ops are built (ops hold strides, not data). An admitted shape gets exactly the S3 plan: the order and the stats are unchanged (s1_check, plus the 304-model order comparison mentioned under Branch and commits).

| grid (pairwise, k x k) | route | planner decision (C thread CPU, median of 21) | with Python model hand-off |
|---|---|---|---|
| w5 | admit (work 4,194) | 0.03 ms | 0.10 ms |
| w10 | admit (work 458,778) | 0.13 ms | 0.40 ms |
| w12 | admit (work 2.7e6) | 0.26 ms | 0.65 ms |
| **w20** | **budget-table** (24-var clique, 2^24 > 2^22, at step 355 of 400) | **0.69 ms** | 1.57 ms |
| w30 (not in the order) | budget-table (step 728 of 900) | 1.96 ms | 3.90 ms |

(out/s56/grid.log, load1 4.65.) Getting w20 under 1 ms took three changes to the min-fill loop, all keeping the same order: the early table exit; one ascending pass over the alive set that both rescores and selects; and an in-place fill decrement for common neighbours of a new fill edge, instead of a full rescore. The interaction graph is now built from the factor scopes (minus observed variables), so the order is decided before any evidence reduction is set up. The Python hand-off, building the model dict and ctypes arrays, costs as much again. In the kernel it is paid inside grounding anyway, which is larger.

All 3.2 families stay inside the default budget, w10 included (largest table 2^14). The 56 beliefs dumps are identical to S3, so they have no declines and coverage 1.0.

**Pin fixtures.** I read "the pin fixtures" as the committed master reference fixtures fixtures/joint/master_sv (21 graphs), checked by s3_check.py. Their answers are unchanged: out/s56/s3_check.log matches out/s3_check.log line for line. The only difference is how many random sets the 3 s oracle timeout skipped (2 vs 4, load-dependent). If another fixture set was meant, tell me which and I'll run it.

## S4 route (adapter): unknown dependence and unknown branches -> Bounded

When the plan has its point answer for a query, bounds_route.py looks at that query's component (its structure is stored on the front-cache entry; values are read at ask time):

- **Unknown dependence.** The trigger: ≥ 2 roots, each with exactly one stated marginal (a fact with c = 1 and 0 < s < 1) and no labelled population counts, and every other variable the output of a deterministic factor. In that case it propagates each of the 2^k premise worlds forward and builds the query and evidence masks. It then calls `jb.lp` (one equality constraint per premise, with the exact Fraction of the stated text) and re-checks with `recheck.certify`: the C basis is checked in exact rationals, with an exact simplex as fallback. The ends are rounded outward. The point is the kernel's own C1-C5 answer, the independence point the design recommends.
- **Unknown branch.** The trigger: a CTV branch stated with c = 0. It enumerates the component's worlds (≤ 14 variables). c_w is the product of the known factors. Each free branch's digit is 1 for t_k, 2 for 1 - t_k, 0 when not involved. It then calls `jb.vertex` over [0, 1]^K, K ≤ 10, with the exact complements passed (the review caveat about NULL complements near 1). The point is the kernel's uniform-law mean.
- From the S4 review: a non-OK status from either primitive is a DECLINE (bounds-lp, bounds-vertex). Cases outside these patterns keep the point and are counted in n["bounds_skipped"]: a free branch used twice in a component (not multilinear), a shared owner, a stated marginal mixed with stochastic structure, or a component that is too large.

Suite harness, 20 rounds (out/s56/s4route/, s4route_table.txt):

| family / size | seed 1 | seed 2 |
|---|---|---|
| unknown-dependence s | sound 1.0, excess 2.8e-18, overcommitted 0, cov 1.0 | same |
| unknown-dependence m | sound 1.0, excess 2.8e-18 | sound 1.0, excess 2.8e-18 |
| unknown-dependence l | sound 1.0, excess 1.4e-17 | sound 1.0, excess 1.4e-17 |
| unidentified-stated s | bounds_sound 1.0, excess 1.3e-14 | bounds_sound 1.0, excess 1.3e-14 |
| unidentified-stated m | bounds_sound 1.0, excess 1.2e-14 | bounds_sound 1.0, excess 1.3e-14 |
| unidentified-stated l | bounds_sound 1.0, excess 1.2e-14 | **bounds_sound 0.848**, excess 1.3e-14 |

Unidentified-stated l seed 2: all 7 misses are IfUntreated y2. Ours is (1-u)·0.32 + u·[0, 1] with u = P(Tendency x2) learned from 220 labelled natural cases, 60 positive, so u = 0.27. The suite's sharp interval uses the world's natural uptake, 0.38. So our interval is 0.11 narrower than sharp and misses posteriors near its top. The paired IfTreated y2 interval (width 1 - u) is 0.11 wider, which is why the mean excess is still about 0. This is the same learning gap every learned point pays; the design reported this family at s and m only. Widening by rate uncertainty is the open decision in the Summary.

Known-answer canaries (tests/test_s56.py): And / Or of two premises with marginals 0.5 and 0.7 give the Fréchet intervals [0.2, 0.5] / [0.7, 1.0], with the independence point 0.35. An unknown branch on a root with rate 0.4 gives [0.32, 0.92], and it collapses to [0.8, 0.8] when the root is observed true.

## Reproduce

    cd kernel/joint && make && (cd ../joint_bounds && make)
    python3 -m unittest discover -s tests -t .           # 34 tests
    python3 s56_check.py edits 1000; python3 s56_check.py device; python3 s56_check.py grid
    python3 s1_check.py; python3 s3_check.py
    CGB_SRC=<ChainerGame 75f1ca9>/src ./run_s4route.sh OUT && python3 s4route_table.py OUT
    CGB_SRC=... python3 beliefs_dump.py . OUT && diff -r out/beliefs_s3 OUT
    CGB_SRC=... python3 bench_s2.py lures:l lures:m treewidth:w10

Run Python without the conda toolchain on PATH (its python lacks the vendored numpy). make needs the toolchain's gcc.

Load: the order caps load1 at 8. It reached 8.4 once, briefly, at 15:43, while a beliefs dump, the suite runs and the unit tests overlapped. Otherwise load1 stayed at 7.5 or below.
