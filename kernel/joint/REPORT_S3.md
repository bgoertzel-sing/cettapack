# cettapack joint tier S3: shared owners (quadrature), master's STV confidence, lures speed-up

## Summary

This task asked the joint kernel to handle a parameter (an "owner") that several parts of a graph share, using quadrature instead of declining it, and to report master's STV confidence along with strength. It also asked for the lures family to be made fast without changing any answer. All five items of the order are done and their checks pass (items 1-2 are the code; their tests are item 3).
- Fixtures: the kernel reproduces master's (S, V, confidence) on all 21 graphs to 1.1e-16. g10 and g21 use master's logged rule laws, as instructed.
- Shared-parameter cases: quadrature matches an exact rational oracle to 1.7e-15.
- PLN compiler: shared rule branches and populations now compile to quadrature latents instead of declining. On 200 random statement sets it agrees with an independent exact oracle to 2.2e-16.
- Suite: all 56 runs give byte-identical beliefs to S2.
- Lures 1,000x: cold 62.3 -> 2.6 ms per query, warm 2.7 -> 1.5 ms.

The slowest step now is the per-query text scan that sets lure facts aside. The replacement is a per-case component index (named below, not built).

Open for a decision:
- **Shared or local branches (Ben).** Should a stated link's uncertain branch be shared across its groundings (C5, the default here) or local to each application (what master does)? Both are implemented, and no suite answer depends on the choice.
- **Not pushed.** The branch hive/t-2026-12-06-cettapack-jsg-s3-owners is local only (head below): the deploy key cannot push to cettapack.

This report supersedes the S2 compiler and S3 master-fixtures reports. The branch contains both of them (fe3a574 + 70c76fc, merged in 86e3aa2).

Commits on top of fe3a574:
- 86e3aa2: merge of the fixtures branch;
- 0b62f5c: owners.py, master_graph.py;
- f5f388a: grid V;
- 4ad7d5f: PLN owners;
- e8d935d: relevance;
- e688d54: Kernel.stv, dumps;
- a4d776e: this report and the check logs (branch head).

## What was built (all under kernel/joint/)

| file | what |
|---|---|
| owners.py | Gauss rule for a Beta(a, b) law (Golub-Welsch on the shifted Jacobi recurrence, numpy). An owner model (S0 format: entries `t<k>` / `1-t<k>`) becomes a plain factor model with one latent per uncertain owner: n = ceil((u+1)/2) nodes for E[N]/E[Z], u = the owner's uses. Second moments: the *grid route* (one latent over the product of every owner's u+1 nodes; Q and Var Z are then sums of squares per grid point) up to 4,096 grid points, else the *doubled route* (two copies of the world bits sharing the latents, pairs give E[N^2] and E[NZ]). Master's event_node_answer V and node_stv confidence. |
| master_graph.py | Master's event-graph reading of a PLN graph (discovery from the query; one bit per atom and per compound; population owners from base rates or tallies; local owners for stated links and facts on roots; refined-rule owners with folded instances; Pearl factors), giving an owner model; `answer()` returns (S, V, confidence). `law_override` takes master's logged laws. |
| pln.py | S2 compiler with S3 owners: the shared-owner decline is replaced by latents (details below); `Kernel.stv()` gives (S, V, confidence); template-level relevance (the lures speed-up). |
| oracles/moments_exact.py | Exact-rational E[N], E[Z], E[N^2], E[NZ], E[Z^2] of an owner model (world polynomials, Beta moments). |
| oracles/pln_owner_enum.py | Exact-rational posterior (and moments) of PLN statement text with $x templates and shared rule-branch owners; shares no code with pln.py, owners.py or the evaluator. |
| fixtures/randpln_owners.py | Seeded random statement sets in which a c < 1 template rule is grounded 2-3 times in one case. |
| s3_check.py, beliefs_dump.py | The checks below; per-belief dumps of the suite games for byte comparison. |

The C evaluator (S1) is unchanged: a latent is just a variable with n states.

### Owners in the compiler (pln.py)

- Under C5 (`stated_branch="shared"`, the default), a rule's c < 1 branch is one owner for all its groundings in a graph, and a root pattern's population law is one owner. An owner used u > 1 times becomes one latent per uncertain branch, with n = ceil((u+1)/2) Gauss nodes of its Beta law. The CPT factor gains the latent(s) in its scope; the latent gets a prior factor with the Gauss weights. Root-owner latents are refilled each round from the current counts (`plan.set_factor`), like S2's root rates.
- Components are joined through a shared owner before pruning: evidence in one component moves the owner and so the answer in another (test_owner_joins_components).
- Cost rule: an owner needing more than `qmax` nodes (default 256) is declined with tag `owner-degree`. A degree that cannot be counted (rule cycle, several producers) stays declined under its S2 tag.
- `stated_branch="local"` is master's reading (fixtures review): a stated link's branches are local to each application, so they are never shared (each use is its mean, which is exact for one use).
- Single-use owners keep S2's mean substitution (exact for E[N]/E[Z]), so a graph without shared owners gives the same model and the same bytes as S2.

### Confidence

S = E[N]/E[Z] and V = min(S(1-S), (Q + max(S,1-S) sqrt(Var Z Q))/E[Z]^2), Q = E[(N-SZ)^2]; confidence = n/(n+k), n = s'(1-s')/V - 1, s' clipped to [1e-6, 1-1e-6] (event_node.pl:154-159, event_values.pl:366-372, as the fixtures recorded). For V every uncertain parameter is an owner (degree 2u in N^2), so n = u+1 nodes. The first version formed Q and Var Z from E[N^2], E[NZ], E[Z^2]; where the query is nearly independent of the owners, Q is a difference of nearly equal numbers and the square root turned a 1e-16 rounding into V errors of 8e-9 (confidence 5e-4 off on random models). The grid route computes Q = sum_g w_g (N_g - S Z_g)^2 and Var Z = sum_g (P_g - w_g)^2/w_g directly; that brought the random-model V error to 9e-17. The doubled route is kept for grids above 4,096 points.

## Results

### Order item 3a: the 21 master fixtures (out/s3_check.log, FIXTURES)

Each graph in fixtures/joint/master_sv/graphs is read by master_graph.py, compiled to an owner model, and answered through owners.py and the S1 evaluator. The kernel's (S, V, confidence) is compared with master's own numbers in out/comparison.json (master 33cca343, hooks on event_node_answer and node_stv; not the reference.py numbers).

| graphs | shared owner (largest use count) | worst |dS| | worst |dV| | worst |d confidence| |
|---|---|---|---|---|
| g01-g09, g11-g20 (19 graphs, laws derived by the kernel) | 1-5 uses | 1.1e-16 | 9.7e-17 | 4.9e-17 |
| g10, g21 with master's logged refined-rule laws | 3 uses (rule branches 0 and 1, population) | 0 | 2.6e-18 | 5.2e-18 |

**21/21 within 1e-9.** 16 graphs have an uncertain owner used more than once, plus g11, whose shared owner is a c = 1 point (the fixtures count it among the 17; a point ties nothing). With the laws the kernel derives itself, g10 is 1.1e-3 off and g21 3.2e-4 off; that is the cause the fixtures review recorded. Master integrated g10's refined rule at its stated law Beta(3.01, 3.01) because its search never sampled the rule (LANGUAGE_SPEC.md:705-706, event_node_contract.md:92-95), and g21's empty branch 0 is master's base-rate-derived Beta(3.2596, 3.2596). For g21's branch 1, the kernel's fold, Beta(4.0101, 4.0101), equals master's logged law. With master's laws substituted (the order's instruction), both match to 1e-16.

### Order item 3b: shared_param cases against the rational oracle (out/s3_check.log, SHARED)

The design's own shared_param.py is in /hive/protocosmo/jsg, which this identity cannot read (permission denied), and its graphs are not given in the design. So the five cases were rebuilt with the table's laws and use counts: k members of one population owner, an And/Or observation rule over them, and a report observed true; the query is member 0. The last case adds k parent bits under a refined rule whose branch 1 is shared. The oracle is oracles/moments_exact.py: exact world polynomials and Beta moments, no quadrature. The S values therefore differ from the design table's (different graphs), but the test is the same: quadrature against exact rationals.

| case | uses | oracle S | dS | d moments (E[N^2], E[NZ], E[Z^2] ratios) | dV | d confidence |
|---|---|---|---|---|---|---|
| k=2, Beta(4,6) | 2 | 0.736000000000000 | 1.1e-16 | 4.4e-16 | 8.3e-17 | 3.0e-18 |
| k=5, Beta(4,6) | 5 | 0.449508840864440 | 1.7e-16 | 1.7e-16 | 0 | 1.7e-18 |
| k=8, Beta(2,2) | 8 | 0.525059665871122 | 4.4e-16 | 2.2e-16 | 6.9e-18 | 1.7e-18 |
| k=10, Beta(31,71) | 10 | 0.312661117606434 | 1.2e-15 | 4.4e-16 | 4.4e-17 | 1.7e-15 |
| k=6, Beta(4,6) + rule branch Beta(9,2) | 6, 6 | 0.464792184935479 | 1.7e-16 | 2.2e-16 | 1.2e-17 | 3.5e-17 |

All are within 1e-12; the worst difference is 1.7e-15. With one Gauss node fewer than the rule, S moves by 1.9e-2, 9.4e-4, 5.0e-6, 9.9e-13 and 1.1e-6, so the node counts are needed. In the Beta(31,71) case, though, the tight law makes the missing node cost only 1e-12. The design measured 1.0e-10 on its own graph.

Also exact:
- The S0 owner-variant random models (seeds 1001-1200, 1-2 owners, 718 queries): S agrees with enum_exact to 2.2e-16.
- On the 310 queries with at most 12 hidden bits: moments to 8.9e-16, V to 9.0e-17 and confidence to 4.7e-13 against moments_exact.

### Owners in the PLN compiler (out/s3_check.log, PLN; tests/test_pln.py)

200 random statement sets (fixtures/randpln_owners.py, 596 queries) are compared with oracles/pln_owner_enum.py:
- C5 (shared): 160 sets compile at least one latent; worst 2.2e-16.
- Master's reading (local): worst 4.4e-16.
- Impossible evidence (3 queries) agrees, and no query is declined.

Kernel.stv against the oracle's exact moments, on 60 sets (scope "graph"):
- shared: 170 queries, S 1.7e-16, V 2.2e-16, confidence 2.1e-13;
- local: 155 queries, V 3.9e-16.

2 and 7 sets were skipped because the exponential moment oracle took over 3 s. Unit tests (21, all OK) cover:
- a shared owner against the oracle in both modes;
- the owner-degree decline;
- a point law, which is not an owner;
- components joined through an owner (evidence on b's chain moves the answer about a).

### Order item 4: lures speed-up and the suite (out/suite_table.md, out/beliefs_s3, out/bench_s3.log)

Template-level relevance (pln.py `ask`): when every template is single-case, a case's ground graph is a copy of the template graph. Facts in a template component that holds no query are then set aside by their first two tokens, before parsing. Such a component factors out of P(q | e) (C1). What it can still do is make the evidence impossible. Zero mass depends only on which entries are exactly 0 or 1, so it is decided once per (component support shape, hard evidence values) with one guarded S2 build, and remembered for the rule-set version. Soft facts are strictly positive and need no guard.

- Suite: 56 runs, worst learned_error 7.5e-16, coverage 1.000, no declines (same as S2).
- Byte identity: the 3,168 beliefs over all 56 games (beliefs_dump.py: every round, every query, repr of the answer) are byte-identical to the S2 kernel's (fe3a574). The sha256 lists are equal (out/beliefs_s2.sha256 vs out/beliefs_s3). tests/test_pln.py also checks relevance on = off on lures.
- Lures 1,000x, thread CPU per query (bench_s2.py, 20 rounds, median):

| lures | before (S2) cold | after cold | before warm | after warm |
|---|---|---|---|---|
| l | 62.3 ms | 2.64 ms | 2.72 ms | 1.55 ms |

Before, the cold time went to grounding (32.1 ms) and pruning (38.1 ms) of the ~1,000 lure facts per case. After, those are 0.17 and 0.31 ms.

### Order item 5: slowest step and its replacement

The slowest step is now **the relevance scan itself**: 2.37 ms of the 2.64 ms cold, and most of the 1.55 ms warm, in lures l. Every query re-splits every fact line of its case in Python to find its template component, so the cost is O(facts in the case) per query, even though almost all of those facts are set aside.

Replacement: index each case's facts once, when the case's evidence is told, as {template component -> lines} (plus the hard-evidence signature per component). The index is updated incrementally as rounds add facts. A query then touches only the lines of its own components, and the guard signatures come from the index without re-reading text. Expected cost is O(facts in the query's components): about the lures s level (0.05 ms warm), independent of the lure count. It was not done here because the order asked only to name it. It changes no answers: same memo, same guard.

## Limits and open points

- **Shared or local stated links.** C5 as the design wrote it shares a stated rule's c < 1 branch across its groundings. Master keeps a stated link's branches local to each application and shares only refined rules and populations (fixtures review, g18/g19). The compiler does both (`stated_branch`). The default is C5, as the order asks. Which one the joint tier should use is open for Ben: the suite families have no such rule, so it changes no suite answer.
- **Master-only laws.** Two kinds of law come from master's search state, not from the statements:
  - a refined rule's law depends on whether the search sampled it (g10);
  - an empty branch is derived from base rates (g21).
  master_graph.py folds the labelled instances, which equals master once master has sampled the rule (g21 branch 1). It does not reimplement the base-rate-derived branch. Both graphs match with master's logged laws, as the order says.
- **Two front ends.** master_graph.py reads master's graph form: base rates, $x populations, refined rules, and discovery from the query. pln.py reads the suite's case form, with $t templates and population counts over labelled cases. They share the owner and confidence code (owners.py) and the C evaluator, not the grounding. Merging them is the "grounding from the chainer's discovery" item that is still open from S2.
- **Kernel.stv** is not cached: it builds a model per call, without plan reuse. The suite asks only for strength, so the cached per-round path (`ask`) gives strength only. Caching moments by shape key the same way is straightforward, but it was not needed here.
- **Moment oracle reach.** The exact moment oracles are exponential. The checks skip models over 12 hidden bits (RANDOM) and sets the PLN oracle cannot finish in 3 s (9 of 120). The fixtures and shared cases have no skips.
- **Relevance** applies when every template is single-case: every atom ends in $t, with no other variable. Otherwise it is off (for example $x templates) and the S2 path runs unchanged. Facts that are not in the flat (: id (P s case) (STV s c)) form always take the S2 path.
- The branch is local only: the deploy key has no write access.

## Reproduce

    cd kernel/joint && make CC=gcc
    python3 -m unittest discover -s tests -t .                      # 21 tests
    python3 s3_check.py                                             # fixtures, shared cases, random owners, PLN owners, stv
    CGB_SRC=<ChainerGame-benchmarks 75f1ca9>/src ./run_suite.sh out/suite && python3 suite_table.py out/suite
    CGB_SRC=... python3 beliefs_dump.py <S2 kernel/joint> /tmp/a && CGB_SRC=... python3 beliefs_dump.py . /tmp/b && diff -r /tmp/a /tmp/b
    CGB_SRC=... python3 bench_s2.py                                 # cold / warm per query
    CGB_SRC=... python3 s2_check.py; CGB_SRC=... python3 s1_check.py # S2 and S1 checks, unchanged

Scope:
- `git diff --name-only fe3a574..HEAD` lists files under kernel/joint/ and fixtures/joint/ only. In fixtures/joint/ that is the merged fixtures branch plus the removal of its stray err.txt (fixtures review, finding 3).
- No C source changed.
- All names are synthetic or come from the suite and the fixtures; nothing is derived from the notes.
