# Joint-subgraph S3 reference fixtures: PeTTaChainer master's (S, V) on shared-owner graphs

Task t-2026-12-06-cettapack-jsg-s3-master-fixtures (goal 2026-11-30-cettapack-pln-kernel). These are the
master-side fixtures for the S3 exit test in the joint-subgraph design: "on >=10 small graphs with shared
owners, the strength and confidence match master's (S, V) to <=1e-9".

## Reproduce (one command)

    MASTER=/path/to/PeTTaChainer ./run_all.sh          # optional arg: steps (default 1000)

`MASTER` must be a PeTTaChainer checkout at 33cca3436747b94402a7f83f245c3aec43322ddf (the script refuses
anything else) whose Python environment (`$MASTER/.venv`, or `PYTHON=...`) imports `pettachainer`, `petta`
and `janus_swi`. Recorded run: pop-os, master 33cca343 (clean), PeTTa runtime identical to PeTTa
pr/compact-datatypes 3681b9ba (`diff -r` of src/), SWI-Prolog 9.3.36 via janus_swi 1.5.3, Python 3.10,
evidence-confidence-k 800 (master's default), 1000 steps per query.

## Files

| file | what |
|---|---|
| `make_graphs.py` | writes `graphs/*.metta` (21 graphs, synthetic names) |
| `graphs/*.metta` | PLN MeTTa as master reads it, plus directive comments `;@query`, `;@refine`, `;@prequery`, `;@shared` |
| `run_master.py` | runs master itself (`PeTTaChainer().query_many_refs`) on one graph; prints JSON |
| `jsg_hooks.pl` | read-only instrumentation: `wrap_predicate/4` around `graph_moments/5`, `event_node:event_node_answer/2` and `event_node:event_node_expectations/5` to log the moments, laws and a(S,V,Kind) master computed. No master file is changed. |
| `reference.py` | independent exact-rational reference (Fractions): parses the .metta, enumerates every world without folding or component splitting, integrates Beta moments exactly, applies the contract's variance bound and node_stv's confidence |
| `compare.py` | compares, writes `out/comparison.json` / `out/comparison.txt` |
| `out/master/*.json` | master's outputs: public answer, hook records (moments as exact rationals, laws, a(S,V,Kind)), commit, steps, k |
| `out/reference.json` | reference outputs: bits, owners and laws, owner use counts, exact E[N], E[Z], E[N^2], E[NZ], E[Z^2], S, V |
| `out/comparison.json` | per graph: master S, V, kind, confidence, public TV, master's scaled and normalized moments and laws, reference values, differences |

(S, V) here is master's `event_node_answer/2` output: S = E[N]/E[Z], V = min(S(1-S), (Q + max(S,1-S) sqrt(Var Z Q))/E[Z]^2)
(event_node.pl:154-159). The STV confidence is node_stv's n/(n+k), n = s(1-s)/V - 1 (event_values.pl:366-372).
Master scales world coefficients before integrating (event_node.pl:41), so its raw E[N], E[Z] carry an arbitrary
scale; the scale-free ratios E[N]/E[Z], E[N^2]/E[Z]^2, E[NZ]/E[Z]^2, E[Z^2]/E[Z]^2 are compared.

## Result (out/comparison.txt)

19 of 21 graphs agree with the reference to <=1.1e-16 on S and <=1.4e-17 on V and confidence (17 graphs have a
shared owner, 15 of them agree). The two that differ (g10, g21) differ only in the *law* master read for a
refined rule's branch, not in the integration: with master's own logged branch laws substituted, the reference
reproduces master's S and V exactly (difference 0). Explanation:

- **g10_rule_and_pop**: master integrates the refined rule's branches at their *stated* law Beta(3.01, 3.01) for
  both branches; the training instances were never folded. Master reads the rule's current RuleTruth value
  (event_graph.pl:225-230, `'sk-value'` of the RuleTruth key), and nothing in this query read the RuleTruth
  goal, which is what folds the instances (LANGUAGE_SPEC.md:715-717 "The first query that reads the goal ...
  folds the instances"; event_node_contract.md:92-95 "With no samples refinement leaves the model unchanged").
  Same answer at 200, 1000 and 5000 steps. The reference folds the labelled instances (Beta(4.01, 4.01) for branch 1).
- **g21_rule_and_pop_warm** (g10 after one query of the RuleTruth goal): branch 1 is now folded and equals the
  reference (Beta(4.01, 4.01)); branch 0 has no instance with a false antecedent, and master derives P(B|not A)
  from the base rates of A and B (LANGUAGE_SPEC.md:701-702 "...or from the base rates of A and B while there are
  none"), giving Beta(3.2596, 3.2596). The reference models only labelled instances, so it keeps the stated
  Beta(3.01, 3.01). This base-rate-derived branch is not reimplemented here.

So the kernel's S3 test should use master's (S, V) from `out/comparison.json`; for the refined-rule graphs the
laws master used are recorded there too (`master_rule_laws`). Laws for g07-g09 (refined rule with labelled
instances, no base rate on the antecedent) agree with the reference's fold n0 s0 + pos + 1, n0 (1-s0) + neg + 1.

## Notes and limits

- Master evaluates some graphs more than once during a query (refresh after samples); the fixture value is the
  last evaluation, and `compare.py` checks that it equals the public answer's strength.
- Float inputs: master computes laws and Pearl factors in floats and converts them to rationals; the reference
  uses the decimal text exactly. The resulting differences are <=1.1e-16.
- g15 is labelled non-shared: its population (A $x) has three members, but only x1 is connected to the query,
  and master (like the reference) does not discover x2, x3. g20 is the shared version.
- g11's shared owner is a c=1 point (points tie nothing); it is counted as shared.
- SWI-Prolog 9.3.36 here vs 10.0.2 in the triage; the event-graph code paths used are pure Prolog arithmetic.
