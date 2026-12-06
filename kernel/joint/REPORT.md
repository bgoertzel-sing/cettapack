# kernel/joint: joint-subgraph tier S2, the PLN -> factor compiler (t-2026-12-06-cettapack-jsg-s2-compiler)

Supersedes: t-2026-12-05-cettapack-jsg-s0-s1

## Summary

Asked: stage S2 of the joint-subgraph design, stacked on the reviewed S0+S1 branch. The kernel should turn the PLN statements of a ChainerGame round into factor models for the S1 C evaluator, covering grounding, compounds, the completions C1-C5, pruning and shape keys. Through a suite adapter, does it match the suite's learned-model oracle on every family the design's prototype covered?

Answer: yes. Branch hive/t-2026-12-06-cettapack-jsg-s2-compiler is cut from 6562326 (S0+S1), and everything is under kernel/joint/. Merging it merges S0+S1 too. pln.py takes the statement text only:
- it grounds the demanded subgraph from the $t templates;
- every And/Or/Not compound becomes one deterministic bit, nested or flat;
- certain links become aliases, roots get population counts and facts follow C4;
- components without a query are pruned, with a guard that still catches impossible evidence in them;
- plans are cached by shape key, and a front cache skips grounding on repeated shapes.

Shared uncertain owners, several producers of one conclusion and rule cycles are declined, with a tag. jsg_backend.py is the `--backend-class` adapter.

Results:
- **Suite, 56 runs.** That is every family and size of design section 3.2 plus the sizes in between, on seeds 1 and 2: explaining-away pair/s/m/l flat and nested, treewidth w2-w10, lures 10x/100x/1,000x, interventions, shared-evidence and late-evidence s/m/l. learned_error is at most 7.5e-16, coverage is 1.000 in every run, and 0 keys were declined (no in-scope family has a shared uncertain owner or several producers). The posterior errors reproduce the prototype's numbers (for example explaining-away l 0.0404, w10 0.0265, lures 1,000x 0.0260).
- **Nested Or = flat Or:** within 2.2e-16 on all 18 suite games replayed both ways, and on 449 random statement sets.
- **Independent check:** 500 random PLN statement sets agree with a new exact-rational enumeration oracle (no shared code) to 2.2e-16 on 1,204 queries. The sets cover links, aliases, Not, constants, c < 1 branches, nested and wide compounds and soft facts. Both sides flag the 119 impossible-evidence queries.
- **Device check:** runs from the committed generator, with all six M values exact to 2.2e-16 and every printed digit matching. The jsg_bench leak is fixed.
- **Time per query** (thread CPU, in-process, cache hit / cold): 14-28 µs / 0.17-0.40 ms on explaining-away s and l, treewidth w3 and w6, and interventions, shared-evidence and late-evidence l; 120 µs / 0.76 ms on w10; 52 µs / 0.63 ms, 0.28 / 4.1 ms and 2.8 / 61 ms on lures 10x, 100x and 1,000x. In the games, where most rounds hit the cache, the suite measured 0.02-0.5 ms per query, and 8.2 ms on lures 1,000x. That compares with 0.03-10 ms for the prototype and 68-1,181 ms for master.

Slowest step: lures 1,000x. Each round parses 6,000 observation facts (1.8 ms) and runs the zero-mass guard over the 3,000 lure variables (0.84 ms). On the 3 cache-miss rounds it also grounds and builds those lure components in Python. Proposed replacement, with the guarantee kept: template-level relevance. The template graph's components are computed once per rule set. Facts in components without a query are skipped before grounding. Their zero-mass guard is compiled once per template component, and skipped where the template has no zero entries. Open: grounding from the chainer's discovery (here, as in the prototype, it is from the templates), the several-producers rule (design section 5) and S3 quadrature. Branch is local only: the deploy key has no write access.

---

## What was built (all under kernel/joint/; S0+S1 files kept, two touched)

| file | role |
|---|---|
| pln.py | **the S2 compiler**: MeTTa statement text -> factor model -> S1 plan (jsg.Plan), with the plan cache and the per-query value feed |
| jsg_backend.py | **suite adapter** (`--backend-class jsg_backend:JointKernel`): turns the harness protocol into statement text and back; declines are listed in its summary |
| oracles/pln_enum.py | independent exact-rational oracle over PLN statements (enumeration of the case's atoms, no aliasing, no pruning, no shared code) |
| fixtures/randpln.py | seeded random PLN statement sets (flat or nested) for the oracle check |
| fixtures/device_gen.py | review carry-over: the synthetic device-family generator; s1_check.py now runs the device check from it by default |
| s2_check.py | random vs rational oracle, nested = flat (random), nested = flat through the suite's game loop |
| run_suite.sh, suite_table.py | acceptance 1/4 runs through the suite's CLI, and their table |
| bench_s2.py | end-to-end per-query time, cold (parse + ground + plan + eval) and warm (cache hit) |
| tests/test_pln.py | unit tests: alias/Not/nested, wide-Or split, nested = flat, multi-producer and shared-owner declines, cycle, impossible evidence, cache reuse = fresh, soft facts, random vs oracle |
| jsg_bench.c | review carry-over: frees its input and output arrays |
| s1_check.py | device check from the committed generator ($JSG_DEVICE_DIR still accepted) |
| REPORT_S0_S1.md | the S0+S1 report, unchanged (moved from REPORT.md) |
| out/ | logs of the runs reported here (out/suite/: one JSON summary per suite run) |

## How the compiler works

Input is statement text only, exactly what any contestant reads: the rules (`statements.rules`), the facts of labelled cases (`observation_facts` + `resolution_facts`), the asked case's facts and its keys as atoms `(Pred subj case)`. The adapter never reads the world, the rates or the scorer.

1. **Parse.** Rules `(: name (Implication A C) (CTV (STV s1 c1) (STV s0 c0)))` become templates (a one-sided STV leaves the other branch at confidence 0). Facts take a split-based fast path (one Python `split` per line) with the general s-expression parser as fallback.
2. **Ground the demanded subgraph.** Backward from the query atoms and the evidence atoms: each atom is unified with the conclusions of the rules indexed under its (predicate, first argument), or its predicate when the template leaves the subject open. One producer: its antecedent is instantiated and its atoms are pushed. None: the atom is a root. Several: the atom is marked `multi-producer` (its producers are still grounded, so the whole component is declined). A variable left unbound by the conclusion marks `unbound-variable`; a rule cycle declines with `cycle`. Nothing below the demanded atoms is grounded, so barren parts never appear.
3. **Factor model (C1-C5).**
   - C1: a rule is the CPT P(C|A) = m1, P(C|not A) = m0.
   - C2: every ground compound (And/Or/Not, nested or flat) is its own deterministic bit, keyed by its ground term, so two rules using the same compound share one bit; And/Or children are deduplicated (idempotent), and a compound wider than 6 is split into a balanced tree of exact sub-compounds (Or(a..z) = Or(Or(a..m), Or(n..z))).
   - Certain links alias: (1,0) makes C the same variable as A, (0,1) makes C = Not A, (1,1) and (0,0) make C a constant. Suite rules such as `effect-e1 (Implication (Or ...) (Effect e1 $t)) (CTV (STV 1 1) (STV 0 1))` therefore cost no variable.
   - C3: a root's rate is the mean of Beta(n1+1, n0+1) over the hard labels of its pattern (the atom without its case argument) in the *other* cases told so far. A case whose labels disagree is dropped from the count. Counts are kept incrementally as facts arrive.
   - C4: a fact (STV 0/1 1) conditions on the atom; any other STV is a Pearl likelihood factor m (m = s at c = 1, else the C5 mean). One report id gives one factor.
   - C5: a branch (STV s c) with c < 1 is Beta(ns+1, n(1-s)+1), n = 800c/(1-c); used once in a graph it enters as its mean. An owner with a non-point law (such a rule branch, or a root's population law) used twice in one component declines that component with `shared-owner` (quadrature is S3). A c = 1 branch is a point law and may be shared freely.
4. **Prune.** Components (union-find over factor scopes) without an unobserved query are dropped. Evidence there cannot move a kept answer, but it can have zero mass. Only a component with a zero table entry can (roots and soft facts are strictly positive), so those components go into a small query-free *guard plan*; if the guard reports zero mass, every answer of the round is `impossible` (the random check has 119 such queries).
5. **Shape key and caches.** Variables are ordered by their case-abstracted term (the asked case replaced by `$t`) and factors by their description, so every build of one shape gives the same model slot for slot. Shape key = sha1 of the factor descriptions (the ground template), the evidence-atom set and the query set. Plans are cached by shape key. A front cache maps (rule-set version, abstracted evidence atoms, abstracted queries) straight to the compiled entry, so a repeat costs no grounding at all.
6. **Per query on a hit.** Parse the round's facts, look up the front cache, write the observed values, `set_factor` the roots whose counted rate moved (and the soft facts), run the guard if there is one, `jsg_run`, read the marginals. Rule CPTs never change within a rule-set version.

## Results

### Acceptance 1: through the suite adapter (out/suite/, out/suite_table.md)

Command per run (run_suite.sh): `python3 -m probes.cli run --family F --size S --seed N --rounds 20 --steps-per-query 16 --compounds flat|nested --backend-class jsg_backend:JointKernel --backend-path kernel/joint`. The suite is ChainerGame-benchmarks 75f1ca9 with 200 labelled cases. Its own `learned_error` is the mean |answer - LearnedOracle|, and a key without an answer scores 0.5 there. Its `coverage` is the share of keys answered.

| family | sizes | runs (seeds 1, 2) | keys | coverage | worst learned_error | declined |
|---|---|---|---|---|---|---|
| explaining-away | pair, s, m, l | 8 | 242 | 1.000 | 7.4e-16 | 0 |
| explaining-away, nested compounds | pair, s, m, l | 8 | 242 | 1.000 | 7.5e-16 | 0 |
| treewidth | w2, w3, w4, w5, w6, w7, w8, w10 | 16 | 1,800 | 1.000 | 4.0e-16 | 0 |
| lures | s (10x), m (100x), l (1,000x) | 6 | 135 | 1.000 | 7.2e-17 | 0 |
| interventions | s, m, l | 6 | 309 | 1.000 | 2.8e-16 | 0 |
| shared-evidence | s, m, l | 6 | 240 | 1.000 | 4.5e-17 | 0 |
| late-evidence | s, m, l | 6 | 200 | 1.000 | 3.9e-17 | 0 |

**Declines, by family: none.** In these families every uncertain owner is a root's population law, used once per case, and every atom has one producer. The decline routes are tested in tests/test_pln.py: multi-producer (the other component is still answered), shared-owner (a c < 1 template branch grounded twice; the same rule with c = 1 is answered), and cycle. A declined key gets no belief, so it would count against coverage.

Posterior error to the true posterior equals the prototype's figures, for example explaining-away l 0.0404 / 0.0101, treewidth w3 0.0218, w10 0.0265 / 0.0356, lures 0.0260 at every lure factor, and interventions m 0.0094. These are the learned-oracle level, so what remains is the cost of learning root rates from the labels.

### Acceptance 2: nested Or = flat Or

- Suite (s2_check.py SUITE-NESTED): the suite's own game loop is run twice through the adapter, with flat and with nested statements, on explaining-away pair/s/m/l, interventions s/m/l and treewidth w3/w6, seeds 1 and 2. That is 18 games and 911 keys. Every belief agrees to within 2.2e-16, and no key is missing on either side.
- Random (s2_check.py NESTED): 449 random statement sets that contain compounds, restated as nested binary compounds, agree to within 2.2e-16.
- The two forms give different plans (for example explaining-away l: largest clique 5 variables flat, 4 nested; 18 vs 23 hidden variables), and the answers still agree.

### Exactness against an independent oracle (out/s2_check.log)

oracles/pln_enum.py reads the same statement text and grounds every rule for the case. It enumerates all assignments of the case's atoms in exact Fractions, with no aliasing, pruning or plan. On 500 random sets (fixtures/randpln.py, seeds 1-500) it agrees with the compiler to within 2.2e-16 on all 1,204 answered queries, and both sides flag the 119 impossible-evidence queries. The sets have 5-11 atoms, 2-4 roots, and 30 labelled cases. The rules mix stochastic, certain-alias, certain-Not, constant and c < 1 links, with And/Or/Not to depth 2 and Ors up to 9 wide; some cases carry soft facts. Unit tests: 10 for the compiler plus the 7 S1 tests, all OK (out/unittest.log).

### Acceptance 3: device check from the committed generator (out/s1_check_s2.log)

fixtures/device_gen.py builds the device family. Its parameters and expected values are the ones the S0+S1 order stated and the reviewed design printed (section 3.1). I checked that it reproduces the earlier private spec file for file. s1_check.py now runs the device check from it by default. M = 1, 3, 10, 11, 100 and 1,000 agree with the rational cutset oracle to within 2.2e-16, and every printed digit matches. The log-scale fallback passes, and all S1 checks pass again (random 3.3e-16, 3,600 edits exact, suite rounds).

### Acceptance 4: time per query, by family (out/bench_s2.log, out/suite_table.md)

bench_s2.py records each game's statement text through the adapter (seed 1), then replays every round in-process. *Cold* means a kernel that holds the rules and the labelled facts but no plan, so the cost is parse + ground + prune/key + C plan compile + evaluate. *Warm* means the same round asked again, which hits the front cache: parse + lookup + value updates + C evaluate. Times are thread CPU, median / max over the 20 rounds, at load1 6.5-7.5. *Game* is the suite's own ms_per_query on seeds 1 / 2. It includes the adapter's conversion to text, and most rounds there are warm. The suite rounds each round's seconds to 1 ms, so game values under about 0.05 ms are coarse. The prototype and master columns are copied from design section 3.2 (seed 1).

| family / size | cold µs/query | of which ground / prune+key / plan | warm µs/query | game ms/q (s1 / s2) | prototype ms/q | master ms/q |
|---|---|---|---|---|---|---|
| explaining-away s | 217 / 255 | 54 / 37 / 89 | 23 / 31 | 0.045 / 0.043 | 0.045 | 181 |
| explaining-away l | 269 / 540 | 88 / 41 / 93 | 20 / 41 | 0.24 / 0.28 | 0.60 | 477 |
| treewidth w3 | 231 / 318 | 87 / 35 / 75 | 14 / 24 | 0.32* / 0.017 | 0.18 | 349 |
| treewidth w6 | 403 / 519 | 201 / 61 / 111 | 15 / 29 | 0.025 / 0.025 | 0.23 | – |
| treewidth w10 | 758 / 1,317 | 321 / 91 / 187 | 120 / 127 | 0.23 / 0.25 | 0.50 | 257 |
| lures s (10x) | 632 / 907 | 233 / 273 / 49 | 52 / 58 | 0.14 / 0.17 | 0.50 | – |
| lures m (100x) | 4,071 / 6,862 | 1,867 / 1,833 / 57 | 279 / 301 | 0.50 / 0.48 | 2.9 | 279 |
| lures l (1,000x) | 61,420 / 80,461 | 24,062 / 36,508 / 113 | 2,809 / 15,571 | 8.3 / 8.1 | 10.3 | 1,181 |
| interventions l | 224 / 421 | 95 / 39 / 69 | 16 / 32 | 0.43 / 0.16 | 0.16 | – |
| shared-evidence l | 172 / 247 | 43 / 32 / 61 | 20 / 50 | 0.083 / 0.017 | 0.05 (s) | – |
| late-evidence l | 357 / 399 | 128 / 70 / 112 | 28 / 43 | 0.025 / 0.050 | 0.05 (s) | – |

\* Round 16 of the w3 seed-1 game took 5.9 ms per query on a cache hit, against 0.02-0.04 ms for the other cached rounds and 0.38 ms for the cold first round. That is a wall-clock stall, not work.

In the warm path the C evaluation is a few µs; Python parsing, key lookup and ctypes make up the rest. Plans per game: 1 for treewidth and late-evidence, 3-13 elsewhere, and 19-20 for shared-evidence m/l, whose evidence set changes every round. The rounds that miss the cache pay the cold cost.

### Slowest step and a faster replacement that keeps the guarantee

The slowest family is **lures 1,000x**: 8.2 ms per query in the game. A warm round costs 2.8 ms per query (there is about one key per round). Of that, 1.8 ms goes on parsing the round's 6,000 observation facts and abstracting their atoms for the cache key. Another 0.84 ms goes on the zero-mass guard: lure chains contain zero CPT entries, so their 3,000 variables are guarded each round. A cold round costs 61 ms. Of that, 24 ms is grounding and modelling those lure components in Python, and 36 ms is pruning plus building their guard plan. These components are then dropped from the answer, which they cannot change.

**Proposed replacement: template-level relevance.** Every rule here is a single-case template, so a case's ground graph is a copy of the template graph.
- Compute the template graph's components once per rule-set version.
- On a query, drop the facts whose (predicate, subject) lies in a component with no query, using a dict lookup on the first two tokens, before parsing or grounding them.
- Compile the zero-mass guard of each such template component once per rule set, since its structure is fixed and only the evidence values change. Skip it entirely when the template has no zero entries; that can be precomputed.

The guarantee is unchanged. The posterior is still exact under C1, because a component without a query factors out of P(q|e), and impossible evidence is still detected. Lures 1,000x then costs about what lures 10x costs now: grounding only the query's component, plus one guard evaluation. For grounding in general, the cold path is Python. A C grounder over interned atoms, behind the same shape key, is the next step once grounding comes from the chainer's discovery rather than templates.

## Limits and decisions I made

- **Grounding is from the $t templates**, as in the prototype. Grounding from the chainer's discovery is the next join, not built here. The case is an atom's last argument (the statements module's convention); a root's population pattern is the atom without it.
- **Several producers:** the component is declined with `multi-producer` (design section 5, still open). Master's certain-positive Or-of-antecedents family is not applied, because the order says decline.
- **Shared owners** with a non-point law are declined (`shared-owner`), as the order says, pending S3 quadrature. In the suite families every uncertain owner (a root's population law) occurs once per case, so nothing was declined. No in-scope family has a link learned from labels (the suite's weak-prior learned links). A c < 1 branch enters as its C5 mean and is not updated from labelled cases; a family that teaches link rates through labels needs that update, which is S3 work.
- **Soft labels** in labelled cases add no count; the summary counts them (0 in every run).
- **Impossible evidence** in a kept component comes from the C evaluator (zero mass). In a dropped component it comes from the guard plan, and only components with a zero table entry are guarded. Conflicting hard reports of one atom are caught directly.
- **Plans** are not evicted. The game runs compiled 1-20 plans per run, and S5/S6 own eviction and the budget.
- **Wide compounds** are split above 6 children (`fanin_split`, exact). That is a constant I chose, so that a single deterministic table stays at 2^7 entries or fewer.
- **Point in time:** answers are points under C1-C5. Bounded answers (S4) are on their own branch, and nothing here routes to them.

## Reproduce

    cd kernel/joint && make CC=gcc                         # build/libjsg.so (S1), build/jsg_bench
    python3 -m unittest discover -s tests -t .             # 17 tests
    CGB_SRC=<ChainerGame-benchmarks 75f1ca9>/src python3 s2_check.py      # random vs rational oracle, nested = flat, suite nested = flat
    CGB_SRC=... python3 s1_check.py                        # S1 checks, device from fixtures/device_gen.py
    CGB_SRC=... ./run_suite.sh out/suite && python3 suite_table.py out/suite
    CGB_SRC=... python3 bench_s2.py                        # cold / warm per-query times

Acceptance 5: `git diff --name-only 6562326..HEAD` lists only kernel/joint/ files. Nothing outside the directory references it, and the C sources are unchanged apart from jsg_bench.c's frees. Every fixture is generated from a seed or from the suite. The device generator carries only what the S0+S1 order and the reviewed design state, as the S0+S1 review allowed.
