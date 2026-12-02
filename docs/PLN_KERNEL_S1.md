# PLN kernel S1 (vm2): rule schemas, firing counts, kernel prototype

Task t-2026-11-30-cettapack-pln-kernel-s1-vm2. Pins: CeTTa a9b3a811 + upstream/cetta/0001-0004,
PeTTaChainer b0e24f9b, PeTTa e038e4db lib overlay, SWI-Prolog 10.0.2 (as S0/P docs).
Machine: vm2. All timings in this document are INDICATIVE (vm2, shared host).

## 1. Rule schemas and traced firing counts

### 1.1 Where rules fire
Every PLN truth-value formula application in PeTTaChainer goes through one function,
`cpu-call` (pettachainer/metta/chainer_utils.metta L539):

    (= (cpu-call $_steps $fun $args) (reduce (reduce (cons $fun $args))))

Callers: backward_chainer.metta L1801, L2126; forward_chainer.metta L1467.
So one `cpu-call` = one rule-schema firing, and `$fun` names the schema.

### 1.2 Counter, and proof that it does not change behaviour
Traced chainer copy (survey/PeTTaChainer-traced, commit 53c15e5a on top of b0e24f9b), one-line change:

    (= (cpu-call $_steps $fun $args) (let $_t (println! (cpu-fire $fun)) (reduce (reduce (cons $fun $args)))))

Sanity gate: stdout with the `(cpu-fire ...)` lines removed must be byte-identical to the untraced
reference on the exact production path (bench/s0/run_workloads.sh, VARIANT symlinked to cetta-base,
own image dir). Result: w1 11/11 SAME, w2 SAME (sha256 bbda4ea3...), w3 SAME (sha256 3afdbd24...,
= S0 evidence r1-r3). Cross-check: smokes 52 fires = S0 fnprof `cpu-call` frames 52.

Rejected first attempt (kept for the record): wrapping the result as
`(trace! (cpu-fire $fun) (reduce ...))` is NOT transparent: trace! collapses the nondeterministic
reduce, w1 runs exit 1 with truncated output (smokes 39 answers -> 1) and w2 answers change. Those
counts were discarded.

### 1.3 Formula firings via cpu-call (RUNS=1, traced rev 53c15e5a; per-file data: pln_kernel_s1_fire_counts.tsv; aggregate folds are NOT included here, see 1.6)

| schema                            |  w1 |  w2 |  w3 | total |
|-----------------------------------|----:|----:|----:|------:|
| CTVModusPonensFormula             | 429 | 151 | 338 |   918 |
| ImplicationCTVFormula             |  78 |  79 | 252 |   409 |
| CTVInversionFormula               |  76 |  48 | 199 |   323 |
| AndFormula                        |  41 |   0 |  78 |   119 |
| MemberInheritanceEvidenceFormula  |   7 |  14 |   0 |    21 |
| NotFormula                        |  16 |   0 |   0 |    16 |
| ExistentialResidualFormula        |   7 |   0 |   0 |     7 |
| WeightedSubsetPosteriorDP         |   3 |   0 |   0 |     3 |
| WeightedSubsetPosteriorMarginal   |   2 |   0 |   0 |     2 |
| OrProjection                      |   2 |   0 |   0 |     2 |
| OrFormula                         |   2 |   0 |   0 |     2 |
| all                               | 663 | 292 | 867 |  1822 |

Three schemas (ModusPonens, ImplicationCTV, Inversion) are 90.6% of all firings (1650/1822)
and 100% of w2/w3 except And (w3) and MemberInheritanceEvidence (w2). Those five are the kernel
scope; the rest stay on the MeTTa path.

### 1.4 Schema semantics (kernel scope; source tv_formulas.metta @ b0e24f9b)
Shared helpers: k=800; c2n(c)=800c/(1-min(c,0.9999)); n2c(n)=n/(n+800);
clip(s)=max(1e-6,min(0.999999,s)); var(s,c)=clip(s)(1-clip(s))/(c2n(c)+1);
conf_from_var(s,V)= V<=0 ? 0.9999 : max(1e-6, nB/(nB+800)), nB=clip(s)(1-clip(s))/min(V,maxvar)-1.

- CTVModusPonensFormula (semidet, L62-66): A=(STV as ac), I=CTV(STV bs_a bc_a, STV bs_na bc_na)
  -> sB = bs_a*as + bs_na*(1-as); conf by first-order variance (ideal-mp-confidence). A CTV first
  argument is reduced to its positive branch. Pure arithmetic, no KB access.
- ImplicationCTVFormula (det, L243-246): CTV input passes through; STV(s,c) -> CTV(STV s c,
  HeuristicNegativeBranch(norm A, norm B, STV s c)) with negative conf 0.25*min(ca,cb,c_i);
  no-evidence normalises to STV 0 0.
- CTVInversionFormula (semidet, L284-303): empty on no-evidence A or B; sb<=0 or >=1 -> zero CTV;
  Frechet-bound inconsistency -> empty (no result); else Bayes ratios s_pos=min(1,sb_a*sa/sb),
  s_neg=min(1,(1-sb_a)*sa/(1-sb)), confidences via delta-method ratio variance.
- AndFormula (semidet, L88-89): independent product s1*s2; conf 0 if either c<=0, else variance-propagated (ideal-prod-confidence).
- MemberInheritanceEvidenceFormula (nondet, compiled_query_runtime L59-60): identity, except
  no-evidence -> empty.

Kernel-relevant property: all five are total pure functions of unboxed (s,c) pairs plus one
"no result" outcome (empty), so a C kernel needs (s,c) doubles in, (s,c[,s,c]) or EMPTY out.

### 1.5 Rule schemas in the note's form
The machine-readable file `docs/pln_kernel_s1_schemas.json` has one entry per schema that fires on
w1-w3 (15 entries: 11 formula schemas plus the 4 aggregate folds of 1.6) with the note's fields: `name`, `premise_ports`, `conclusion_ports`,
`tv_formula`, `monotonicity_or_approximation`, `cache_key_fields`, `allowed_lowerings`, plus
`signature_at` / `clauses_at` (file:line at b0e24f9b), `firings` (per workload, per file),
`firings_total` and `s1_kernel_scope`.

| schema | premise ports -> conclusion | status | S1 lowering |
|---|---|---|---|
| CTVModusPonens | A:TV, I:CTV(A->B) -> B:STV | conf first-order approx. | native C + MeTTa fallback |
| ImplicationCTV | A, B, I:STV/CTV -> I:CTV | heuristic negative branch | native C + MeTTa fallback |
| CTVInversion | A, B, I:CTV -> CTV(B->A) or EMPTY | ratio, conf approx., guarded EMPTY | native C + MeTTa fallback |
| And | A, B -> STV | independence approx. | native C + MeTTa fallback |
| MemberInheritanceEvidence | M -> TV or EMPTY | exact | native C + MeTTa fallback |
| Not, Or, OrProjection, ExistentialResidual, WSP-DP, WSP-Marginal | see json | see json | MeTTa only (32 firings, w1 only) |

Cache key = schema name + premise atoms + premise TVs. Every kernel schema is a pure function of
its premise TVs, so a cached message stays valid until a premise TV is revised.

### 1.6 Aggregate folds (bypass cpu-call)
FoldAllCompiled / GroupedFoldAllCompiled are dispatched to the aggregate goal heap
(backward_chainer.metta L2200) and finish in `finish-aggregate` (L298), so 1.3 never saw them.
Trace v4 (traced rev 794a89d = v3 + wrapper `(finish-aggregate F A)` that prints
`(fold-fire FINISH RESULT)` around the renamed raw definition) counts them. Gate: stdout minus
cpu-fire/fold-fire lines is byte-identical to the reference on w1 11/11, w2 (bbda4ea3...) and
w3 (3afdbd24...); cpu-call counts equal v2 exactly. Per-file data: pln_kernel_s1_fold_counts.tsv.

| fold finish                                   | w1 tv | w1 empty | w2 tv | w2 empty | w3 tv | w3 empty |
|-----------------------------------------------|------:|---------:|------:|---------:|------:|---------:|
| base-rate (BaseRateTv)                        |    74 |       12 |     0 |        0 |    86 |      200 |
| weighted-base-rate-with-prior-in-universe     |   116 |        4 |    66 |        0 |     0 |        0 |
| member-inheritance                            |     0 |       74 |     0 |       14 |     0 |        0 |
| identity                                      |    16 |        0 |     0 |        0 |     0 |        0 |
| all                                           |   206 |       90 |    66 |       14 |    86 |      200 |

Totals: w1 296, w2 80, w3 286 (662). With these, every w2 formula input is accounted for: replay of
all 292 cpu-call firings with pln_ref.py finds 840/898 input STVs bit-exact equal to earlier cpu-call
or fold outputs; the other 32 distinct values are KB facts, the (1,1) assumption and (0,1)
negative branches. On w3 the 286 base-rate folds do not feed the answers (the kernel reproduces
all 3 w3 answers bit-exact from facts + main rules alone); which formulas consume them on w3 is
not yet traced (open item; they are not needed for the w3 answers).

## 2. Demand/supply kernel prototype

### 2.1 Prototype v2 (standalone C, kernel/pln_kernel2.c)
- Input: flat KB exported from the workload's compileadd file (kernel/export_kb2.py):
  `F id s c` (STV fact), `R concl n p1..pn s_pos c_pos s_neg c_neg` (Implication with CTV,
  And-premises flattened in source order), `Q id` (query target).
- demand: backward DFS from each query over rules whose conclusion is the demanded atom; marks
  the active subgraph.
- supply: forward evaluation over the active subgraph only, one cached message (s,c) per node;
  And is a LEFT fold over premises in source order (a right fold differs by 2e-17 on w3, so the
  order is part of the contract); unknown leaf or cycle -> EMPTY (no answer).
- Arithmetic: unboxed doubles, gcc -O2 -ffp-contract=off (no FMA contraction, to keep IEEE results
  equal to the SWI-Prolog float path).

### 2.2 Known-answer canary on w3 (full KB)
KB: 1398 facts, 1239 rules (main + noise back/forward + heads), 3 queries. Demand marks 720 of
2637 nodes and 639 rules; noise-forward rules are never demanded, noise-back chains are demanded
but reach no fact leaf (EMPTY, 0 firings). Supply fires And 78 and ModusPonens 39 (main chain
only). All 3 answer TVs are BIT-EXACT vs the reference stdout:
(STV 1.0 0.05085472120822434), (STV 1.0 0.05706801292975959), (STV 1.0 0.04436822887274694).

### 2.3 Per-firing equivalence of the kernel arithmetic (trace v5)
Trace v5 (traced rev 2fdcf9f = v4 + `(cpu-out FUN RESULT)` printed for every result of every
cpu-call) gives MeTTa ground-truth input->output pairs for every formula firing. Gate: stdout minus
all trace lines is byte-identical to the reference (w1 11/11 vs out/pilot, w2 bbda4ea3..., w3 3afdbd24...).
kernel/fire_check.py recomputes each firing with pln_ref.py (same arithmetic and operation order
as kernel/pln_kernel2.c) and compares. Tolerance used: 0 (bit-exact double equality).

| schema | w1 | w2 | w3 |
|---|---|---|---|
| CTVModusPonensFormula | 429/429 bit-exact | 151/151 bit-exact | 338/338 bit-exact |
| ImplicationCTVFormula | 78/78 bit-exact | 79/79 bit-exact | 252/252 bit-exact |
| CTVInversionFormula | 54 bit-exact + 22 EMPTY agree = 76/76 | 23 bit-exact + 25 EMPTY agree = 48/48 | 199/199 EMPTY agree |
| AndFormula | 41/41 bit-exact | (none fire) | 78/78 bit-exact |
| MemberInheritanceEvidenceFormula | 7/7 EMPTY agree | 14/14 EMPTY agree | (none fire) |

max_abs_diff = 0 everywhere: all 1790 kernel-scope firings on w1-w3 agree (value or EMPTY). Not/Or/OrProjection/ExistentialResidual/WSP-* (32 firings, w1 only)
are outside kernel scope and stay on the MeTTa path.

C check (not only the Python reference): kernel/fire_export.py writes all 1790 firings with their
MeTTa inputs and cpu-out results to kernel/fires_v5.txt; kernel/pln_fire_check.c (same arithmetic as
kernel/pln_kernel2.c, gcc -O2 -ffp-contract=off -std=c11) recomputes each one. Result
(kernel/fcheck.out): ModusPonens 918/918, And 119/119, ImplicationCTV CTV pass-through 309/309,
ImplicationCTV STV 100/100, Inversion 323/323 (incl. EMPTY and consistency-check rejections),
MemberInheritance 21/21; TOTAL 1790/1790 bit-exact, 0 mismatches. Tolerance 0 is therefore justified:
with -ffp-contract=off and the MeTTa operation order kept, IEEE doubles reproduce SWI-Prolog floats exactly.
Any non-zero difference in step 3 must therefore come from fold order or structure, not from the C formulas.

### 2.4 w2 base-rate priors: static values suffice for the answers
The w2 prior folds (weighted-base-rate-with-prior-in-universe, 66 firings) are
merge(STV 1/|atoms| 1e-6, WeightedBaseRateTv(acc)) with mass (1/|inheritance subjects|) x c per
sample and conf min(1, msum); w2 has 64 atoms and 61 subjects, and there is no universe-size writer
in the image, so the no-universe path is live. A static model (samples = all KB statements
(Inheritance Y X)) reproduces 120 of the 126 prior arguments consumed by ImplicationCTV bit-exact.
The other 6 are intermediate snapshots of folds that are refined during search (derived entity-chain
samples), so the chainer's intermediate TVs ARE search-order dependent. kernel/answer_static_check.py walks every w2 answer derivation back to its folds and finds that
all fold values used by the 6 answers (2-5 each) occur in the static value set. That check is
WEAKER than it looks: it tests value membership, not that the value is the static prior of the
right atom. Counter-example: for mem_savings (e_savings -> c_much) ans0 uses prior(c_much) = 1/64,
whereas the all-subjects static model gives c_much a 1-sample prior; a concept-subjects-only model
fits c_much but not c_panel (fold L475). Whether one static prior per atom reproduces the w2 answers
is therefore decided end-to-end in 2.5, not here. OPEN RISK for go/no-go: per-atom priors may depend
on search order.

### 2.5 w2 end-to-end with a static kernel (kernel/w2_kernel_v3.py)
Model: forward simple paths entity -> target over KB Inheritance edges; chain
MP((1,1) assumption, ImplicationCTV(prior(src), prior(dst), stmt)); one static prior per atom
(concept-subjects model, 2.4). Against the 14 reference answer lines (6 non-empty, 8 empty):

| query | ref | static kernel | explanation |
|---|---|---|---|
| Q5, Q7, Q9 (-> c_tower) | TV | BIT-EXACT | static priors = priors consumed |
| Q1 e_savings->c_soil | TV | diff 1.7e-3 | chainer used prior(c_soil)=default 1/64 (fold not yet refined); replay with consumed priors BIT-EXACT |
| Q4 e_resets->c_tower | TV | diff 6e-8 | chainer used default 1/64 for c_promoted; replay with consumed priors BIT-EXACT |
| Q11 e_savings->c_panel | TV | no forward path | generator-labelled NEGATIVE goal, not deductively reachable; chainer answers via Inversion (reverse edge), not in v3 |
| Q0, Q2, Q3, Q6, Q8 | EMPTY | kernel finds a path | all 5 are generator-labelled POSITIVE goals reachable in 3-4 taxonomy hops (bench/s1/check_w2_goals.py); the chainer leaves them unanswered at query budget 100 (5 of 10 positive goals answered). Chainer incompleteness, not a kernel error |

Finding: given the priors the chainer actually consumed, every w2 answer is reproduced bit-exact
(also implied by the 1790/1790 per-firing check in 2.3). But which prior snapshot gets consumed
depends on search order: the same concept (c_tower) gets its refined prior in Q5/7/9, while
c_soil (Q1) and c_promoted (Q4) get the default. A static demand/supply fixpoint cannot match this
without reproducing the chainer's fold scheduling. This is the main go/no-go risk: TVs would be
"more converged" but not identical, so equivalence needs a stated tolerance or the chainer's
semantics have to be pinned to final-fold values first.

### 2.6 w1 end-to-end through the C kernel (kernel/export_kb3.py + kernel/pln_kernel3.c)
pln_kernel3.c extends v2 with the ops w1 needs: Inversion (CTV pos/neg halves), revision/merge,
Or fold and OrProjection (ExistentialResidual), weighted base-rate folds with prior (in the chainer's
float summation order), and member-inheritance lifts. export_kb3.py compiles each example's
compileadd/test/query forms into a demand DAG. Each formula got its own canary first (kernel/canaries). Re-run on 2026-12-01 against the committed files:
canary3, 3c, 3d, 3f, 3g, 3h, 3i and 3j print values identical to their embedded expected values. canary3b (rev conf, ~2.5e-10),
canary3e (rev/fin, ~3e-10 strength, ~1e-11 conf) and canary3k (KWD conf ~1.6e-9, projected-KWD conf ~4e-12) do NOT
match to 17 digits: their embedded values came from earlier, hand-ordered formula drafts and were not refreshed after
the summation order was aligned with the chainer. They are development scaffolding, not evidence. The equivalence
evidence is the end-to-end comparison (2.3 per firing, 2.6 w1, 4 w3, 5.1 w4), which does not depend on them.
Unit = one test/query answer (conclusion + STV). "Exact" = identical IEEE doubles. Reference = PeTTaChainer
b0e24f9b traced r1 stdout.

| example | result |
|---|---|
| direct | 3/3 exact |
| machine_failure_inversion | 4/4 exact |
| toothbrush | 1/1 exact |
| raveninduction_implication_pettachainer | 2/2 exact (CTV pos+neg) |
| raveninduction | 1/1 exact |
| deductionrevision | 3/3 exact |
| smokes | 1/1 exact |
| existential_residual | 5/5 exact (2 rounds; per-query KB snapshot, felix added between rounds) |
| **total** | **20/20 exact over 8 examples** |
| flyingraven | DIFF EXPLAINED: the chainer refines the Bird/flies fold base rates mid-search from partial derived answers, so the values depend on search order. The kernel builds the direct path only: (0.98999624927280083, 0.90006320640002524) vs the chainer's Sam answer (0.9636833710184354, 0.902011854694304). Sam was reconstructed exactly by hand as MERGE(MP@L118, Not(MP@L78)); the refined flies base rate needs >= 3 mid-search children (evidence/s1-2026-12-01/fr_search/fr_search*.py). |
| flyingraven (Pingu, Q1/Q2) | DIFF, NOT IMPLEMENTED: the kernel has no Not op. export_kb3 silently drops rule penguinsDoNotFly (its head is a Not atom), so the Pingu DAG is only the pinguPenguin/penguinBird/birdFlies MP chain: kernel (0.98999624927280083, 0.90006320640002524) vs chainer (0.49640488254968673, 0.9475028689003524), which merge/revises that chain with the negated penguinsDoNotFly proof. flyingraven is therefore 0/3 (Sam + 2 Pingu). Not handling is deferred to M6. |
| base_rate_acceptance_game_pettachainer | NOT RUN THROUGH THE KERNEL (empty arm): its 6 tests are boolean accepted? forms, which export_kb3 does not parse, so the exported DAG is empty and pln_kernel3 answers 0 queries. Mechanism (chainer side, from its stdout): the ProbePaysOff base rate is refolded across the 6 accept-tv queries of one shared KB, (0.2939, 0.0121) at Fast and (0.2296, 0.0121) at Local vs static (0.9, 0.000999); this is the same order-dependence as flyingraven Sam. An earlier 4/6-boolean comparison came from an uncommitted hand model and is WITHDRAWN. |
| stationops_fold_inverse | OUT OF KERNEL SCOPE, empty arm: its 3 tests check numbers from Compute atoms (WeightedSubsetPosteriorDP/Marginal), not STVs; export_kb3 emits an empty DAG with 0 queries. |

The Pingu diff is a missing op (Not, above). The Sam and brag diffs have the same mechanism as w2 Q1/Q4 (2.5): base rates whose value depends on search or query order.
A static demand/supply fixpoint cannot reproduce them without replaying the chainer's fold scheduling.
Known limit: export_kb3's generic join does not scale to w4 (39920 compileadds, timeout at 300 s), so w4 uses
the v2 path (export_kb2 + pln_kernel2). An indexed exporter is an M6 item.
Timing for this run is in section 4.1.

## 3. Integration point (decision)
Options considered:
1. Formula-level: native C bridge for the 5 kernel schemas behind `cpu-call` (petta_libpl.c standard
   bridge table L931; (STV s c) arrives as Prolog list [STV,s,c], floats via PL_get/put_float).
   Bit-exact is easy (2.3: 1790/1790), but the gain is capped by the arithmetic's share of run time.
   w1-w3 have 1822 formula firings in runs of 20-57 s; S0_PROFILE.md puts the time in frontier/agenda
   heaps (advance-frontier-waiter-heap 13% self on w1, 23% incl. on w3) and KB ingestion
   (add-to-kb 23% incl., externalize 9%, internalize 4% on w3). No tv_formulas row appears among the
   hot rows. Expected speedup: negligible.
2. Query-level (chosen for the prototype): at `query` entry, if the goal and the KB fragment it can
   reach are in kernel scope (static KB, Implication/And/CTV rules, kernel-scope schemas only), run
   demand (backward DFS from the goal), then supply (forward cached TVs) over a flat KB index that is
   kept up to date by compileadd, and return the answer(s). Anything else falls back to PeTTaChainer
   unchanged. This removes the search machinery that dominates the profile. The prototype runs it
   as an external pre-pass (export_kb2.py -> pln_kernel2), which keeps the CeTTa pin untouched.
   An in-process version would be a new bridge predicate with the same flat KB maintained on compileadd.
3. Ingestion-level only (flat KB index built natively at compileadd): helps the 23% ingestion share,
   but does not touch query time. It is a prerequisite for 2, not an alternative.

Why 2: it is the only option whose ceiling matches the order's "much faster end to end". The w3
query phase drops from tens of seconds to ~13 us (section 4). Its costs, which are the go/no-go risks:
(a) proof terms: the chainer prints full proof trees (by/conjunction/fold wrappers); the kernel
    has the same graph, but emitting identical proof terms is not implemented in S1;
(b) search-order-dependent priors (2.4, 2.5): on w2 a static fixpoint differs from the chainer
    on Q1 (1.7e-3) and Q4 (6e-8), so equivalence there needs a stated tolerance or a chainer change;
(c) w2 completeness: the chainer leaves 5 of the 10 positive w2 goals unanswered (3-4 hops,
    query budget 100) and answers the negative goal Q11 via Inversion. A complete kernel therefore
    returns MORE answers than the chainer, so "same conclusions" needs the chainer's budget semantics
    or an agreed superset criterion;
(d) scope: Inversion reverse edges and the inheritance/member scaffolds are not yet in the C kernel.

## 4. Indicative timing on vm2 (INDICATIVE: shared host; chainer ingestion-only split still open)
Kernel side, w3 full KB (1398 facts, 1239 rules, 3 queries), RUNS=3, gnutime + in-process clock:

| phase | r1 | r2 | r3 |
|---|---|---|---|
| ingestion: kernel/export_kb2.py (compileadd text -> flat KB) | 0.02 s | 0.02 s | 0.05 s |
| kernel build: gcc -O2 -ffp-contract=off (once) | 0.20 s | | |
| demand+supply, 3 queries (kernel/pln_bench.c, BENCH_REPS=10000, mean per batch) | 13.20 us | 13.09 us | 12.94 us |

Per batch: 720 of 2637 atoms demanded, 639 rule visits, And 78, MP 39. Answers are recomputed and
summed inside the timed loop (sink = 10000 x sum of the 3 answer confidences), and the printed output
is byte-identical across runs (sha256 4b677690...). pln_bench.c is pln_kernel2.c plus the timing
loop only.
Chainer, same workload, RUNS=3 sequential fresh processes on cetta-base (bench/s0/run_workloads.sh
base, default CHAINER_REV b0e24f9), wall 57.44 / 53.40 / 55.09 s, user 51.52 / 50.23 / 50.51 s, all
exit 0. These include ingesting 3957 compileadd atoms; chainer ingestion-only timing is still open.
Indicative end-to-end ratio on w3 (kernel ingest + build + run vs chainer wall) is ~0.3 s vs ~55 s;
the kernel's query phase alone is ~13 us vs tens of seconds. Both are vm2 numbers on a shared host.
Runner deviation: bench/s0/run_workloads.sh is modified in this branch (2 lines): CHAINER_REV and the
time binary (TIME_BIN, default /usr/bin/time) can now be overridden from the environment. With
both unset the behaviour is the same as S0. vm2 has no /usr/bin/time, so the runs here used
TIME_BIN=shim/gnutime.

### 4.1 w1 end to end, paired RUNS=3 (bench/s1/kernel/run_w1_k3.sh; evidence/s1-2026-12-01/w1k3_r3)
Cold processes, rounds paired, arm order alternating (odd rounds chainer first). Chainer = base cetta image,
one process per example. Kernel = gcc build of pln_kernel3 (once per round) + export_kb3 + pln_kernel3 per
example, each timed. A RUNS=1 pilot ran first. Structural check on pilot and all 3 rounds x 11 examples:
DAG and kernel output byte-identical to the reference, chainer exit 0, no failed tests.

| example | chainer wall (median) | kernel export + eval (median) | ratio |
|---|---|---|---|
| deductionrevision | 3.05 s | 0.05 s | 61x |
| flyingraven | 7.51 s | 0.05 s (Not rule dropped, 0/3 exact) | not comparable |
| raveninduction | 3.62 s | 0.10 s | 36x |
| base_rate_acceptance_game_pettachainer | 8.87 s | 0.06 s (EMPTY arm, 0 answers) | n/a |
| direct | 0.73 s | 0.02 s | 36x |
| existential_residual | 1.36 s | 0.03 s | 45x |
| machine_failure_inversion | 1.22 s | 0.05 s | 24x |
| raveninduction_implication_pettachainer | 0.85 s | 0.06 s | 14x |
| smokes | 17.52 s | 0.07 s | 250x |
| stationops_fold_inverse | 0.98 s | 0.08 s (EMPTY arm, 0 answers) | n/a |
| toothbrush | 1.84 s | 0.04 s | 46x |

The brag and stationops kernel arms are EMPTY: export_kb3 emits a DAG with 0 queries for them (2.6), so their
kernel times measure only exporter start-up. The flyingraven kernel arm drops the Not rule, so it does less work than
the chainer. None of these three is a like-for-like comparison, and the headline excludes them.

Headline, the 8 bit-exact examples only (per-round sums, median of 3):
chainer 29.57 / 26.90 / 33.58 s; kernel export+eval 0.44 / 0.61 / 0.33 s; build 0.35 / 0.27 / 0.26 s.
Median: chainer 29.57 s vs kernel 0.44 s + build 0.27 s, about 42x including the build.
For reference only: 9 examples (without the empty arms) 37.08 s vs 0.51 + 0.27 s = 48x; all 11 rows 48.16 s vs
0.75 + 0.27 s = 47x (includes empty and non-comparable arms; superseded, do not cite).
INDICATIVE only: shared vm2 host, timer resolution 0.01 s, and kernel eval is mostly at or below that resolution, so
the per-example ratios are rough. The w1 ratio is much smaller than w3/w4 because w1 programs are tiny and the
chainer's time there is mostly process start-up and ingestion. Recomputed from the committed evidence
evidence/s1-2026-12-01/w1k3_r3 (time files per round).

## 5. w4 static-KB workload (bench/s1/gen_w4.py)
Generator: bench/s1/gen_w4.py wraps bench/s0/gen_workloads.gen_benchgen unchanged; seed 20261201
committed in the script; paths 10, depth 4, width 3; each of the 10 BenchTarget queries is issued
twice (repeated queries). Output: 39920 compileadds (w3 3957, 10.1x), 810 base facts (w3 81, 10x),
400 main rules in depth-4 And/MP chains, 20 queries; sha256 45a0711a... (7.1 MB, regenerated on
demand, not committed).
Kernel: ingestion 0.11 s; 14110 facts, 12500 rules; demand marks 7260 of 26610 atoms; And 820,
MP 410. All 20 answers are bit-exact against an independent Python reference (pln_ref memo with
left-fold And x MP over the main rules).
Chainer pilot on w4 (1 run, cetta-base, same runner command as run_workloads, timeout 1800): exit 0,
wall 1132.21 s, user 986.57 s, max RSS 1.07 GB, stderr empty. Its 20 answer TVs are bit-exact equal to
the kernel's 20 answers, in order (stdout sha256 08d2acb4..., 52441 lines, not committed).
Indicative w4 ratio: chainer ~1132 s vs kernel ingestion 0.11 s (+ 0.20 s build; query phase not timed
separately on w4, it is included in bench/s1/run_s1_popos.sh).
Kernel w4 timing (kernel/pln_bench.c, BENCH_REPS=1000, RUNS=3, run while the chainer w4 pilot used
another core, so indicative only): demand+supply for the 20-query batch 385.3 / 427.1 / 441.7 us;
whole process (load KB + 1000 reps + output) 0.48 / 0.45 / 0.47 s wall, user 0.18-0.19 s, max RSS
~8.5 MB; printed output byte-identical across runs (sha256 6c870702...).

### 5.1 w4 paired RUNS=3 (bench/s1/kernel/run_w4_k.sh; evidence/s1-2026-12-01/w4k_r3, without the three identical 15.6 MB chainer stdouts, whose sha256 is in chainer_stdout.sha256)
Cold processes, rounds paired, arm order alternating (odd rounds chainer first). Kernel = kernel2 path
(export_kb2 + pln_kernel2), with build, ingestion (export) and eval each timed. w4 sha256 45a0711a... (gen_w4.py).
Structural check: chainer exit 0 in every round, and 20/20 answers bit-exact kernel vs chainer in every round (answers.txt).

| phase | r1 | r2 | r3 | median |
|---|---|---|---|---|
| chainer wall | 1292.50 | 1185.21 | 1365.64 | 1292.50 s |
| kernel build | 12.27 | 0.16 | 2.95 | 2.95 s |
| kernel ingestion (export_kb2) | 0.66 | 0.11 | 0.36 | 0.36 s |
| kernel eval (pln_kernel2) | 0.01 | 0.01 | 0.01 | 0.01 s |

Chainer median 1292.50 s vs kernel build 2.95 + export 0.36 + eval 0.01 s: about 389x incl. build, 3493x excl. build; answers 20/20 bit-exact in all 3 rounds. INDICATIVE: shared vm2 host; build wall outliers come from IO contention (user time about 0.1 s);
eval is at the 0.01 s timer resolution.

## 6. Provisional go/no-go (vm2 numbers; pop-os RUNS=5 numbers in section 8)

| evidence | result |
|---|---|
| kernel arithmetic vs MeTTa, per firing, w1-w3 (2.3) | 1790/1790 bit-exact (tolerance 0) |
| w1 answers end to end, export_kb3 + pln_kernel3 (2.6) | 20/20 bit-exact over 8 examples; 2 examples diff explained (search/query-order base rates); 1 out of kernel scope (Compute atoms) |
| w1 time, paired RUNS=3 (4.1) | 8 bit-exact examples: median chainer 29.57 s vs kernel export+eval 0.44 s + build 0.27 s (~42x incl. build); empty arms (brag, stationops) and flyingraven (Not dropped) excluded |
| w3 answers, full KB incl. noise (2.2) | 3/3 bit-exact |
| w3 time, indicative (4) | chainer 53.4-57.4 s wall; kernel ingest 0.02-0.05 s + build 0.20 s + query ~13 us |
| w4 answers (5) | 20/20 bit-exact vs independent reference and vs chainer |
| w4 time, paired RUNS=3 (5.1) | chainer median 1292.50 s vs kernel build 2.95 + export 0.36 + eval 0.01 s: about 389x incl. build, 3493x excl. build; answers 20/20 bit-exact in all 3 rounds |
| w2 answers, static kernel (2.5) | 3/6 bit-exact; waived for S1, see 6.2 |

### 6.1 Decision, scoped to fragments
GO for a scoped M6 build on the rule families below, where the kernel is bit-exact against the chainer and
one to three orders of magnitude faster end to end on vm2 (indicative).
Covered (exact on w1/w3/w4): CTV modus ponens, And (and And-fold), ImplicationCTV built from base rates,
CTV Inversion (pos and neg halves), revision/merge of alternative proofs, Or-fold and OrProjection
(KnownExistential / ExistentialResidual / ExistentialClaim), weighted base-rate fold with concept prior
(chainer summation order), BaseRateTv (wsum/csum, csum/(csum+800)), member-inheritance lifts with a
hypothetical subject.
Not covered (NO-GO for claiming equivalence):
1. base rates refolded mid-search or across queries from derived answers (flyingraven, base_rate_acceptance_game,
   w2 Q1/Q4). A static fixpoint gives the first-fire value; matching the chainer would mean replaying its scheduling;
2. Compute atoms (WeightedSubsetPosteriorDP/Marginal, stationops). These are non-TV numbers; the kernel would call out;
3. proof-term emission identical to the chainer's (not in S1);
4. exporter scaling: export_kb3's generic join times out on w4 (39920 compileadds). w4 runs on the v2 path. An indexed exporter is an M6 item.
5. Not (w1 flyingraven, penguinsDoNotFly): pln_kernel3 has no Not op and export_kb3 silently drops Not-headed rules (Pingu diff, 2.6). M6 must add Not and make the exporter refuse, not drop, unsupported heads;
6. boolean accepted? test forms (base_rate_acceptance_game): not parsed by export_kb3, so no kernel answers.

### 6.2 w2 waiver
w2 is not run end to end through pln_kernel3 in S1. The static Python kernel (2.5) gives 3/6 bit-exact.
Q1 (1.7e-3) and Q4 (6e-8) differ only through search-order-dependent priors (not-covered item 1), and they are bit-exact
when the kernel is given the priors the chainer actually consumed. Q11 needed Inversion, which pln_kernel3 now has but
which was not re-run on w2. Completeness also differs: the chainer answers 5/10 positive goals and the kernel finds paths for the
other 5. Settling w2 needs an equivalence rule for order-dependent priors (pin the chainer to final-fold values or
accept a stated tolerance) and a completeness rule (superset allowed or not). Both are decisions for M6, not S1 data.

### 6.3 Bridge and chainer ingestion split: deferred to M6
The kernel runs as an external pre-pass (export, then a C process). The in-process bridge (predicate + flat KB
maintained at compileadd) and a chainer ingestion-only timing are deferred to M6. The S0 profiles (S0_PROFILE 4.2)
bound what the bridge can gain. On w3 (static KB, ingestion-heavy), add-to-kb is 23% inclusive, externalize-compiled-addition
9% and internalize-runtime-addition 4%, so ingestion is roughly a quarter of chainer time and inference/search
the rest. On w1 and w2 the time is search machinery (advance-frontier-waiter-heap 60% / 36% inclusive,
commit-proof-candidate-heap 56% on w1). Formula arithmetic is not a hot row on any of them. The kernel's gain therefore comes from
replacing search, not arithmetic, and an in-process bridge must keep ingestion off the critical path to keep it.
The decision stays provisional until the pop-os RUNS=5 run (bench/s1/run_s1_popos.sh) confirms the ratios.

## 7. Deviations and evidence
- bench/s0/run_workloads.sh: `CHAINER_REV` is now `${CHAINER_REV:-b0e24f9b...}`, so it can be
  overridden from the environment. The default is unchanged. The override was used only for the
  traced runs (traced copy of PeTTaChainer; revs 53c15e5a v2, 17616f1 v3, 794a89d v4, 2fdcf9f v5),
  each under its own VARIANT/image directory.
- Evidence: evidence/s1-2026-12-01/ (firing/fold tallies, kernel outputs, the per-firing check log,
  w3 chainer timing logs), with SHA256SUMS. The large trace stdouts are not committed. They can be
  regenerated from the branch: bench/s1/trace/ holds the five trace patches (0001-0005, format-patch
  of b0e24f9b..2fdcf9f), run_trace.sh (applies them with git am, runs w1-w3 RUNS=1, tallies) and the
  tally scripts tally_fires.py / fold_tally.py; see bench/s1/trace/README.md.
- The vm2-only w4 chainer pilot scripts (w4_pilot.sh, w4_watch.sh; they hold vm2 absolute paths and a
  PID) are moved out of bench/s1/kernel into evidence/s1-2026-12-01/chainer_w4/ as a record only.
- w1 end to end (2.6, 4.1): harness bench/s1/kernel/run_w1_k3.sh + sum_w1_k3.py. The vm2 RUNS=1 pilot and
  RUNS=3 run passed the structural check (3 rounds x 11 examples: DAG and kernel output byte-identical to
  reference, chainer exit 0, no failed tests). Per-formula canaries are in bench/s1/kernel/canaries/.
  A second, independently written w1 harness (interleaved, build counted once) gave 57.4x on the 8
  exact examples, consistent with 4.1. It is kept as a vm2 cross-check only and is not committed.
- w4 paired (5): harness bench/s1/kernel/run_w4_k.sh (kernel2 path, because export_kb3 does not scale to w4).
  The kernel-only RUNS=1 pilot passed the structural check: 20/20 answers bit-exact vs the chainer pilot.
  w4 file sha256 45a0711ab32ba365a9cee984e3ca8fcb145b079eae5792fbdb098a4a4814afb4 (gen_w4.py, seed committed).
- Gross outliers in build wall time (5.3 s and 12.3 s wall at about 0.1 s user) come from shared-host IO
  contention on vm2. Build is reported as a median and kept separate from ingestion and eval.

## 8. pop-os paired RUNS=5 (quotable; bench/s1/run_s1_popos.sh; evidence/s1-popos-2026-12-01)
Task t-2026-12-01-cettapack-pln-kernel-s1-popos. Host pop-os (8 cores, gcc 11.4.0, Python 3.10.12, GNU time);
cettapack 92360bc (this branch: 27ae36c + the two script fixes); cetta-base sha256 7446c483... (the S0/P build,
source tree ac09fd5c = a fresh a9b3a811 + upstream/cetta/0001-0004 apply; SWI-Prolog 10.0.2), PeTTaChainer b0e24f9b,
PeTTa e038e4db lib overlay. w3 sha256 8fca85cd..., w4 sha256 45a0711a....
Every workload is paired per round with the arm order alternating (odd rounds chainer first), and every process is cold.
The kernel is rebuilt every round, and build, export and query are each timed and all counted.
Values are median [min..max] over 5 rounds, wall s. Paired speedup = chainer_r / (build_r + export_r + query_r), median over rounds.

| workload | chainer | kernel build | kernel export | kernel query | kernel total | paired speedup |
|---|---|---|---|---|---|---|
| w1, 8 in-scope examples (sums) | 22.81 [22.23..24.57] | 0.12 [0.11..0.13] | 0.09 [0.09..0.12] | 0.00 [0.00..0.00] | 0.22 [0.21..0.25] | 103.7x [98.3..112.2] |
| w3 (benchgen, 3 queries) | 59.52 [58.88..60.14] | 0.08 [0.08..0.09] | 0.02 [0.02..0.02] | 0.00 [0.00..0.00] | 0.10 [0.10..0.11] | 594.7x [535.3..595.8] |
| w4 (static KB, 20 queries) | 1230.34 [1179.71..1291.32] | 0.09 [0.09..0.10] | 0.11 [0.11..0.12] | 0.01 [0.01..0.01] | 0.21 [0.21..0.23] | 5770.8x [5129.2..6149.1] |

In-process query time (pln_bench, BENCH_REPS=1000, not part of the totals): w3 12.01 [11.01..13.42] us per batch,
w4 161.14 [145.23..180.72] us per batch. pln_kernel3 (w1) has no in-process timer; its per-example eval is below the 0.01 s
timer resolution, as is the w3 query process. The kernel totals are therefore dominated by build and export, and the speedups move
by about 10% depending on whether one 0.01 s tick lands in a round.
Scope: the w1 headline uses the 8 like-for-like examples (deductionrevision, raveninduction, direct, existential_residual,
machine_failure_inversion, raveninduction_implication_pettachainer, smokes, toothbrush). Excluded, though still timed by the harness:
flyingraven (chainer 7.55 s median; DIFF: mid-search base-rate refinement, and no Not op), base_rate_acceptance_game_pettachainer
(6.26 s; EMPTY arm: boolean accepted? tests not parsed) and stationops_fold_inverse (0.53 s; EMPTY arm: Compute atoms). See 2.6.
Equivalence, per round, against the chainer output of the same round: w1 20/20 exact on the 8 examples in all 5 rounds, checked
against the chainer's actual printed values (check_w1_k3.py, finding 2). w3 3/3 and w4 20/20 bit-exact in all 5 rounds, with
chainer exit 0, all kernel exits 0, and pln_bench output identical to pln_kernel2.
Host load during the run (07:35-09:26Z): 1-minute loadavg median 3.71, range 2.69-5.93 (222 samples, host/s1-popos-load.txt;
top snapshots in host/s1-popos-top.txt). The background was pop-upgrade spinning about one core for the whole run, the openclaw
gateway in bursts, and other agents' python jobs. Nothing else from this task ran. The w4 chainer is single-threaded (user time
about 99.6% of wall), and its rounds spread +-5%.
Compared with vm2: w1 42x -> 104x and w4 389x -> 5771x. Most of the w4 change is the kernel build (vm2 median 2.95 s
from IO outliers vs 0.09 s here). The chainer w4 medians are similar (1292 vs 1230 s).
Regenerate: `python3 bench/s1/kernel/sum_s1_popos.py evidence/s1-popos-2026-12-01/run 5` reproduces run/SUMMARY.txt
byte for byte. The five w4 chainer stdouts (15.6 MB each) are not committed. Their sha256 values are in w4_chainer_stdout.sha256,
and the full set is in /srv/hive-evidence/t-2026-12-01-cettapack-pln-kernel-s1-popos/ (run/SHA256SUMS lists them).
Pilot (sanity gate): w1 RUNS=1 and w3 RUNS=2 through the same scripts (evidence pilot/). The first pilot attempt lost all
chainer outputs because a relative OUTDIR broke inside the chainer's `cd` into the image. The equivalence checks refused it
(0/18, MISSING chainer reference), and the harnesses now make OUTDIR absolute. check_w1_k3.py negative test: one perturbed
digit in a chainer 'is' value -> FAIL, exit 1; a missing chainer stdout -> FAIL (MISSING).
