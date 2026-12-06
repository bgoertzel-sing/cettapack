# kernel/joint: joint-subgraph tier S0 + S1 (t-2026-12-05-cettapack-jsg-s0-s1)

## Summary

Asked: stages S0 and S1 of the joint-subgraph design. S0 is a set of exact oracles kept as fixtures. S1 is a C plan compiler plus a junction-tree primitive, with a small C API and a Python binding. Is there a C evaluator whose answers equal independent oracles to 1e-12 on random models and on Ben's device example, at the speeds the design measured?

Answer: yes. Everything is under kernel/joint/ on branch hive/t-2026-12-05-cettapack-jsg-s0-s1.
- **S0:** 200 seeded random binary models (3-18 hidden bits, mixed links, And/Or/Not, soft facts; 63 also with shared Beta owners). On all of them three independent oracles agree: a flat float enumeration, an exact integer E[N]/E[Z] enumeration and a rational cutset-conditioning oracle. The worst float-vs-exact gap is 1.8e-14, and the two exact oracles give identical Fractions.
- **S1 accuracy:** the C evaluator agrees with the oracles to 3.3e-16 on all 200 models (400 plans: the default plan plus a fan-2 / degree-cap-2 stress plan). On the device example at M = 1, 3, 10, 11, 100 and 1,000 it agrees with the exact rationals to 2.2e-16, and the rationals reproduce every printed value of the note. On suite rounds (explaining-away s/m/l, treewidth w3/w6/w10, seeds 1 and 2) it equals the suite's own exact posterior to 5e-15.
- **Edits:** 3,600 random value edits re-run only their dirty ops and equal a fresh plan exactly.

Speed (median thread-CPU time of 15 runs, load1 5-6). Explaining-away l takes 2.2 µs (seed 1) and 1.5 µs (seed 2) per evaluation, against a 10 µs target. w10 takes 0.83 ms, against a 2 ms target. That is CPU time: in the loaded final run, w10 wall time reached 3.4-4.6 ms because the thread was descheduled, while a quieter run gave 0.84 ms wall. Device M=1,000 takes 102 µs, against the prototype's 86 µs (the order sets no target for it). Editing one observation on the device example re-runs 12 of 1,101 ops in 1.5 µs; the design saw 12 of 1,192. Nothing outside kernel/joint/ changed, so the 1a acceptance is unchanged by construction; how I checked is below.

Slowest remaining step: w10 evaluation, 0.83 ms. 89% of its odometer steps fall in the few 13-variable cliques, and only 1.2% of the products are structural zeros, so skipping determinism would buy little. The proposed replacement is per-shape native code for hot shapes. The design measured 2.8x on w10 for it, but gcc takes about 12 s per shape, so it pays only beyond about 10^4 evaluations of one shape. A cheaper partial step is a best-of-k elimination order: 30 random tie-breaks gave w10 plans from 321k to 679k work units, against 397k for the current plan, so best-of-k would save about 19%. For a new shape, planning costs more than one evaluation (device M=1,000: 5.6-7.5 ms to plan, 0.1 ms to evaluate). Its remaining O(h²) scan can go to an indexed heap, and S5's shape-key cache plans each shape only once.

Decision I made: the order says the repository must hold no note-derived content. So the device-example spec (parameters, observation batch and the note's printed values) is kept outside the repo, in the protomega2 work dir. The repo's oracles and checks are generic: s1_check.py runs the device check when JSG_DEVICE_DIR points at the spec. Open: the suite's LearnedOracle core (World.posterior) is callable through oracles/suite_bridge.py. Its rate learning over a game history needs a whole game, so I leave it to S2. Branch local only: the deploy key has no write access.

## What was built (kernel/joint/, nothing else touched)

| file | role |
|---|---|
| jsg.h, jsg.c | C plan compiler + jt_run primitive, C API (about 750 lines, no dependency on the rest of cettapack) |
| jsg.py | ctypes binding (Plan: run, set_obs, set_factor, run_dirty, stats; to_text for the C bench) |
| jsg_bench.c, bench.sh | C timing harness (thread CPU time and wall time, median of runs; edit dirty-op count, checked against a fresh plan); bench.sh refuses at load1 > 8 |
| oracles/enum_float.py | S0 oracle 1: flat sum over all worlds in floats; shared owners via log-Beta moments |
| oracles/enum_exact.py | S0 oracle 2: depth-first exact integer sum, owners as polynomials integrated with exact Beta moments, S = E[N]/E[Z] |
| oracles/cutset_exact.py | S0 oracle 3: cutset conditioning in rationals, identical components grouped and powered (the device-family oracle; generic) |
| oracles/suite_bridge.py | optional: suite round -> model JSON + the suite's own exact posterior (needs $CGB_SRC) |
| fixtures/randmodels.py, fixtures/random_oracles.jsonl | the 200 seeds (1001-1200), generator, and the oracle answers (floats correctly rounded from the exact Fractions, plus a sha256 of the exact values) |
| s0_oracles.py, s1_check.py, tests/test_jsg.py | S0 exit, S1 exit, quick unit tests (stdlib unittest) |
| out/ | logs of the runs reported here |

The oracles import neither jsg.py nor the library. They read the same model JSON and use different algorithms (sum over worlds, cutset conditioning), so they cannot agree with the evaluator by construction.

## S1 design (as built)

- **Plan per shape** (structure, observed set, queries, pairs). Evidence is not copied: each factor with observed variables becomes a *view* into its own table, and a new observation only moves the view's base offset.
- **Elimination order:** min-fill, ties broken by clique weight. Fill is scored only for variables of degree <= the cap (default 48). When no capped candidate is left, the order falls back to min degree, which handles shared variables such as H and R with 1,000 neighbours. Scores are rescored only where the graph changed, and clique weights are kept up to date incrementally.
- **Bucket junction tree:** one clique per eliminated variable. Factors go to the bucket of their first-eliminated variable.
- **Collect pass:** a product-tree fan-in capped at 12. Every message is normalised and log P(E) is accumulated (frexp mantissa/exponent, a single log at readout).
- **Distribute pass:** runs only toward buckets holding a queried variable. The cavity products reuse the product tree, so a child's cavity needs at most fan+1 inputs per level.
- **Readouts:** marginals. Pair queries use the design's conditioning readout, P(a|E)·P(b|E,a), through a clamp slot on a and the dirty-op path.
- **jt_run:** the appendix's strided product-then-sum odometer. When an op's linear sum underflows (below 1e-280), that op is recomputed in log scale (log-sum-exp). Zero mass is reported as "evidence impossible", and impossibility is tracked as plan state across edits.
- **Edits:** a consumer graph region -> ops. set_obs / set_factor mark the views; run_dirty re-runs the affected ops in program order from a min-heap.

## Results

S0 exit (out/s0_oracles.log): 200 models, 63 owner variants. Worst gaps: float vs exact 1.84e-14, cutset vs exact 0 (identical Fractions), owner float vs exact 2.7e-15. **PASS** (tolerance 1e-12).

S1 exit (out/s1_check.log):

| check | result |
|---|---|
| random models, 200 x 2 plans, marginals + pairs vs exact | worst 3.3e-16, log P(E) relative 8.4e-15, 0 fails |
| 3,600 random edits (obs flips, table edits), run_dirty vs fresh plan | worst 0 (bit-identical); 34.6% of plan ops re-run on these small models |
| device M = 1, 3, 10, 11, 100, 1000 vs rational oracle | worst 2.2e-16 at every M; the oracle's values round to every printed digit of the note |
| device M = 100, 1000 with the fan cap off (log-scale fallback) | 1.1e-16, 1.4e-17 |
| suite rounds (ChainerGame 75f1ca9): explaining-away s/m/l, treewidth w3/w6/w10, seeds 1-2 | worst 4.6e-15 against the suite's float posterior |

Speed (bench.sh; out/bench.log; median thread-CPU time of 15 runs; load1 noted there):

| model | hidden | ops | max clique | work units | eval median | ns/unit | target |
|---|---|---|---|---|---|---|---|
| device M=1000 | 1,002 | 1,103 | 3 | 37,454 | 102 µs (wall 141 µs) | 2.7 | prototype 86 µs (no target) |
| device M=100 | 102 | 120 | 3 | 4,282 | 11.6 µs | 2.7 | |
| explaining-away l seed 1 / 2 | 17 / 16 | 32 / 24 | 5 | 990 / 654 | 2.2 / 1.5 µs | 2.2 / 2.3 | <= 10 µs: met |
| treewidth w10 seed 1 / 2 | 369 | 427 | 13 | 396,534 | 0.83 / 0.83 ms | 2.1 | <= 2 ms: met (CPU) |

Load1 was 6.1 to 6.5 during this run (out/bench.log). Wall-clock medians match the CPU medians when the host is quiet: an earlier run at load1 5.4 (out/bench_quiet.log, commit 7550b32, same plans) gave w10 0.84 ms wall and device 102 µs wall. Under load spikes the thread gets descheduled. In this run w10's wall median reached 3.4-4.6 ms, which would miss the 2 ms target on wall time. The evaluation work itself is 0.83 ms. Plan time: device M=1000 5.6-7.5 ms, w10 1.2 ms, explaining-away l 0.05 ms.

Edit (acceptance 4): device M=1000, flip of device 500's first report: 12 of 1,101 ops are dirty (the design saw 12 of 1,192). With the pair readout it is 14 dirty ops, plus two clamp re-runs. The result equals a fresh plan exactly.

## Review notes for S0-S1

- **Finding 3 (enumeration cost units).** The design's 2^h·(F+1) is the cost of *one query per pass*. Its 405k units at device M=10 are 2^12 × 3 × 33: three queries, F = 32 factors, one unit per factor lookup plus one accumulate. The corrected formula is Q·2^h·(F+1) when each query is its own pass, or 2^h·(F+Q) when one pass accumulates all Q queries, as enum_float does. Units are table lookups or accumulates per world.
- **Finding 4 (view law).** Noted for S3: event_node.pl also has a view distribution Beta(ns, n(1-s)), with no +1 and a Bernoulli at c=0. The S0 owner oracle uses integer Beta(alpha, beta) laws directly, so it is not affected. S3 must pick stored vs view law when mapping an STV to an owner.

## Acceptance 5 and 6: how checked

- **5:** `git diff --name-only c830219a04c0..HEAD` lists only kernel/joint/*. The base has no kernel/ directory, and no file outside kernel/joint references it (git grep). The top-level Makefile, the router (bench/sc1/accept), the exporter (bench/s1/kernel/export_kb3.py) and the 1a acceptance inputs are byte-identical to the base. So the last 1a acceptance at c830219 stands. I did not re-run accept.sh: it is a long chainer run on shared vm2 (13 workloads, 3 rounds, up to 5 arms each), and none of its inputs changed.
- **6:** The device spec (parameters, observation batch, the note's values) lives outside the repo, in the protomega2 work dir (tmp/jsg/private). A grep of kernel/joint for the note's values and vocabulary finds nothing. One random-fixture float, 0.85610187..., contains the digit string 0.8561; it is unrelated to the note. The random fixtures come from seeds.

## Reproduce

    cd kernel/joint && make            # build/libjsg.so, build/jsg_bench (gcc -O2)
    python3 s0_oracles.py              # S0 exit, rewrites fixtures/random_oracles.jsonl
    JSG_DEVICE_DIR=<spec dir> CGB_SRC=<suite>/src JSG_BENCH_DIR=<dir> python3 s1_check.py
    ./bench.sh <dir> 15                # speed + edit (text models from s1_check / jsg.to_text)
    python3 -m unittest discover -s tests -t .

## Limits

- **Bucket tree, not merged maximal cliques:** non-maximal buckets cost extra small ops (device: 1,103 ops vs the prototype's 1,192 with its own counting).
- **No barren-node pruning:** that is S2 grounding. Suite models are evaluated whole.
- **Pair readout** costs two clamp re-runs of the dirty path per pair.
- **Timings are thread-CPU medians on shared vm2:** wall medians are in bench.log; they match the CPU medians except under load spikes.
