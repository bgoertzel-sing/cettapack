# P4B: the exporter's cycle-cut memo (t-2026-12-07-cettapack-sc-p4b-exporter-cycle)

Branch hive/t-2026-12-07-cettapack-sc-p4b-exporter-cycle, from cettapack main 572cf8d (P4A merged as PR #41, so this
branch supersedes nothing). Evidence: evidence/p4b-2026-12-07/ (README.md lists the commands, builds and the
sanity-gate ledger). ProtoMegaBot2's bench/sc-fe and route1a.sh are untouched.

## 1. The bug

export_kb3.py and its C port cpx_exp.c build the demand DAG by a memoized depth-first search over goal keys
(kb, atom). A key already on the demand stack ("busy") returns "no node": the edge is cut as a cycle. The memo then
cached every finished node by key alone. A node built while some ancestor K was busy lacks the proofs that pass
through K, and the memo handed that cut node out later where K is not busy. P4A traced w2 q11: c_fermentation (node
397) was built while c_soil was busy, so its derivation from c_soil was cut, and the cut node was reused under
c_panel, where c_soil is not on the stack. The chainer's proof of q11 in the production run (inverted inh_panel <- by
inh_soil <- by inh_telescope <- by inh_much <- mii mem_savings) is therefore not in main's DAG (section 5, table 5.1).

The same memo had a second, opposite fault: a node built with nothing cut was reused everywhere, including below an
ancestor its own proofs pass through. Such a reuse puts a proof into the DAG that repeats a goal on its path, which
the chainer's cycle check (backward_chainer.metta, noncyclic-proof-source-ids: "proof paths ... consumed by one of
its own ancestors" are dropped) never builds. Fixing only the first fault exposes the second on w2 q12 (section 2.3).

## 2. The fix

### 2.1 Semantics

node(kb, a) under demand stack B stands for the proofs of a that repeat no goal of B, which is what the chainer's
cycle check admits. A memo entry for key k records:

- D: the busy keys its construction cut (k itself excluded). A cut in a derivation that was then skipped counts too,
  because without the cut it might not be skipped.
- U: the keys of the node() results its sources hang on, k included (UOF of every node() result reached below its
  sources through nodes built in the same call).

The entry is reused under B only if D <= B and U is disjoint from B. Several entries per key are kept in build order;
the first valid one is used, otherwise the node is rebuilt (and its entry appended).

### 2.2 Why the rule is exact

Let N be the entry's node, built under B0. Its proofs are the proofs of k that avoid D (the construction cut exactly
D, and visited every other key it needed). Under B with D <= B and U disjoint from B:

- every proof in N avoids B, because the keys its proofs use are in U, so N <= rebuild(B);
- a rebuild under B cuts at least D, since D <= B, so rebuild(B) has only proofs that avoid D, and every proof of k
  that avoids D is in N. So rebuild(B) <= N.

Hence N = rebuild(B), at the level of proof sets. The diagnostic exporter bench/sc1/p4b/p4b_exactctx.py (not on any
path) replaces the rule with the literal one: R = every key the construction visited, and reuse only if B & R = D.
It defines the same proof sets and rebuilds more often. It agrees with the production rule on every value: w2 14/14
roots bit-identical under pln_kernel4 --exact, and 96/96 corpus programs bit-identical under pln_kernel3 --plain.

Termination: a node() call either returns at once (busy, or a valid entry) or adds its key to B before recursing,
and B only grows along a recursion path, so every path has at most as many calls as there are keys. Cycles are still
cut; the rule only decides when a finished node may be reused. A rebuild costs time, and in the worst case the number
of distinct contexts is exponential. Observed: on w2 the Python export goes from about 3.2 s to 6.7 s, the C export
stays below 1 s, and the DAG grows from 474 to 2035 nodes (section 6).

### 2.3 Rules considered

| rule | w2 nodes | w2 values vs exact | corpus programs changed vs main (of 96) |
|---|---|---|---|
| main: reuse by key | 474 | q1, q6, q11, q12, q13 differ | - |
| reuse only if D <= busy (the order's minimal wording) | 2691 | q12 differs (keeps a goal-repeating proof: c 0.07376457826 vs 0.07376457789) | not measured on the whole corpus (replaced before its run finished) |
| literal exact context (B & R = D), diagnostic | 2406 | equal by definition | 13 |
| production: D <= busy and U disjoint from busy | 2035 | equal 14/14 | 12 entries (6 programs in suite and 1a, w2, test_forward_backward_compose) |

Hash-consing the production DAG (same op, constants, label and children) gives 793 distinct nodes, the same number as
for the literal exact-context DAG, which is consistent with both encoding the same proofs (section 7).

### 2.4 Code

- export_kb3.py node(): MEMO (key -> [(D, U, node, srcs)]), DEP (one D accumulator per open call), UOF and ukeys();
  the busy check moved ahead of the memo lookup (a key cannot be answered from the memo inside its own construction);
  SRCS is set from the entry on a memo hit (P5 reads the sources of the node node() just returned); ids keeps the
  first build of a key, as before, for the P5/P7 work count.
- cpx_exp.c node(): the same, with sorted uint64 key arrays, a busy stack (bstk, mirroring BUSY including the keys a
  Refuse leaves behind) and per-node entry pointers (uofe/uofq, stamped with the query).
- Both exporters are byte-identical with each other on 96/97 corpus programs. The 97th, test_backward_open_query_results,
  fails in both before and after the fix (Python times out or runs out of memory, C stops with CPX_MEMORY_LIMIT), as on main.

## 3. Regression: every corpus program's export, main vs this branch

The p2c corpus (bench/sc1/cpx/p2c_cmp.sh: 58 suite files, the 13 1a programs, w4, 51 fbx and 24 fbx9 programs, 97
entries). Python export of main (572cf8d) against this branch:

- 84 unchanged byte for byte; 1 fails on both (test_backward_open_query_results);
- 12 changed: deductionrevision, flyingraven, machine_failure_inversion, raveninduction,
  raveninduction_implication_pettachainer (each as a suite file and as a 1a program), test_forward_backward_compose
  (suite), and s0_w2_wmtm (1a).

For the 11 changed programs other than w2, every query value is bit-identical under pln_kernel3 --plain and
pln_kernel4 --exact, and the proof texts (proof_proto2.py) are identical. The only change is extra nodes: a node first
built under a cut is rebuilt in another context. raveninduction (6 -> 7 nodes) is the smallest case. The hyp leaf of
(Inheritance HYP raven) was first built while rv1 was on the stack, so its route through rv1 was cut. Under rv2 it is
rebuilt, because rv1 is no longer busy. In that context the route through rv1 needs raven, which is now busy, so it
is cut again and the rebuild is an identical leaf. w2 is the only program whose values change (section 5); the router
serves no w2 query (w2 is chainer-only in 1a). The served suite and 1a programs are re-gated against the chainer by
the acceptance runs (section 4).

## 4. Acceptance (suite and 1a, RUNS=3)

(filled from the chain; see section 8)

## 5. w2: the fixed closure against the chainer

### 5.1 Method

The chainer cannot be run "at budget B" on the production file without every earlier query's search warming its
store (the production b100 run answers q11, a single-query b100 run does not). So each query runs alone:
bench/sc1/p4b/w2_chain.sh writes p4b_q<i>_b<B>.metta = the production header + that one query with its budget
replaced, and runs it at B = 100, 500, 1000, 2000 and 4000 (cetta 40a16c29, timeout 1800 s, 6 GB address-space cap).
Each single-query program is exported by main's exporter and by this branch's (the export depends on the budget only
through the P9/P57 refusal gates, which w2 never reaches), and the closure value is pln_kernel4 --exact on that DAG.

Containment is structural (bench/sc1/p4b/p4b_contain.py). The chainer's printed proof term is matched against the
DAG with proof_proto2.py's proof forms. A choice node (X, max confidence; R, revision) contains a term if one of its
alternatives does, or, for a (merge/revision ..), if its operands match distinct alternatives. (ctx proof K) matches
any hyp leaf. A shape query matches as (inheritance-implication-fold (total-implication A B)), with A and B each
matched at the root. CONTAINED means the whole term matches, including the base-rate proofs printed in
(inverted N with PA PB). CONTAINED-SKELETON means the derivation matches but PA/PB differ. MISSING means even the
derivation is absent. Controls: a renamed rule inside the derivation gives MISSING, a renamed element inside a
base-rate fold gives CONTAINED-SKELETON, and the q11 production proof is MISSING in main's DAG (5.2).

Witness mode restricts every choice node on the matched path to the alternative the chainer's proof took and
evaluates that restricted DAG with pln_kernel4. This checks whether the DAG gives the chainer's proof the chainer's TV.

### 5.2 The production run (budget 100, all 14 queries in one file, P3B's plain r1 output)

| q | main's DAG | this branch's DAG |
|---|---|---|
| 1, 4, 5, 7, 9 | CONTAINED | CONTAINED |
| 11 | **MISSING**: ((inverted (inheritance-implication inh_panel) with ..) (by (inheritance-implication inh_soil) ..)) | CONTAINED-SKELETON |
| 0, 2, 3, 6, 8, 10, 12, 13 | no chainer answer | no chainer answer |

This is P4A's traced proof. The fix puts it in the DAG.

### 5.3 Single-query runs, budgets 100-4000

(table: section 8.2, evidence w2/w2_table.tsv)

### 5.4 Where the closure is the chainer's limit, and the exception

Containment holds on every run: every printed chainer proof is in the fixed DAG as a derivation. Where the base-rate
proofs agree (CONTAINED), the witness evaluation reproduces the chainer's TV bit for bit when the chainer's base
rates equal the exporter's: q0 b500-b2000, q4 b500-b2000, q5, q7 and q9 b500-b1000. On those queries the closure
equals the chainer from b500 on. That is the limit, reached.

The exception is the base rate, not the cycle cut. The chainer's base rates are FoldAll results over every proof of
(Inheritance $x C) in its proof store, derived members included. The proof term shows this:
(foldall-proof inh_much (by note1_impl mem_watchdog) (by note1_impl mem_with)). These folds depend on what the search
has found so far, so they move with the budget. The exporter's base rates are fixed folds over the KB's facts
(fold_br, "KB facts are fixed once parsing is done"). Evidence:

- the same proof text gets different TVs at different budgets (evidence w2/w2_tvdrift.txt). For example, q2's single
  proof prints 0.738/0.098 at b500, 0.6287/0.89996 at b1000 and 0.6405/0.566 at b2000. q1's proof has 4 TVs at 4
  budgets. Only the base rates can differ between those runs;
- q6, q11, q12 and q13 are CONTAINED-SKELETON: the printed fold elements include derived members;
- the witness TVs for q1, q2, q3 and q8 (fully CONTAINED) differ from the chainer's, and q11's witness is empty
  (fact-only base rates make that inversion inconsistent).

So on q1, q2, q3, q6, q8, q11, q12 and q13 the closure contains the chainer's proofs but not its values. The chainer
evaluates the same derivation with search-dependent base rates, and its answer is not monotone in the budget (q2's
confidence goes 0.098, 0.900, 0.566). No exporter memo can close that gap. It needs a base-rate model: either the
exporter's fold counts derived members (a fixpoint, because base rates feed the inversions that derive members), or
the contract declares fact-only base rates as part of its observation. Section 9 proposes it as a follow-up.

## 6. P4A's certificates on the fixed DAG

p4a_serve.sh, cold with the verification in the foreground, this branch's t_cc (in-process C export) and
pln_kernel4 (unchanged, sha 755a16e6):

| check | P4A (main's DAG, 474 nodes) | this branch (2035 nodes) |
|---|---|---|
| interval certificate (eps 2^-13 / 2^-7) | 14/14 contained, 12 values + 2 no proof, 202 certified nodes | 14/14 contained, 14 values (8 intervals, 6 exact), 452 certified nodes, 0 empty roots |
| exact certificate | 14/14 bit-exact, 474 nodes | 14/14 bit-exact, 2035 nodes |
| replayer | ACCEPT both | ACCEPT both |
| warm requests | same as cold | same as cold (2/2 per contract) |
| seeded bad bounds (seed 20261210) | 36 of 18 kinds, 36/36 with the matching reason | 34 of 17 kinds (empty_flip has no target: no root is empty), 34/34 rejected, 33/34 with the expected reason; nulls 2/2 accepted |
| budget table | 3 intervals at 2^-13/2^-7 | 8 intervals at 2^-13/2^-7; at 2^-16/2^-10 4 intervals (P4A: 0) |

The one seed rejected for another reason: tau_lowered on q12 (tau 2^-16 -> 2^-17, pruned set kept) is rejected as
MASS_UNDERSTATED at node 1804 rather than PRUNE_RULE. Lowering tau brings nodes into the live sub-DAG, which adds
influence paths, so the certificate's recorded influences really are understated. The replayer reports the first
violated check, and the certificate is bad either way. The generator's expected-reason set for that kind is P4A's,
left unchanged. Per-query values: evidence p4a_checks/w2_answers.tsv.

## 7. The slowest step

(filled below)
