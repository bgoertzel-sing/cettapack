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

P4A's chain with this task's paths (evidence scripts/chain.sh). Code frozen at 4ced458. The only commit after it
before the chain finished is 533a49e, the evidence-only matcher, which is on no served path ("dirty=1" in chain.log).
t_cc sha d5049c56, main's t_cc for flags off edc5ad85 (a reproducible build of 572cf8d, same as P4A's).

| check | result | P4A (for reference) |
|---|---|---|
| pilot (sanity gate) | direct ACCEPT, forced bad certificate rejected (TV_MISMATCH) | same |
| suite RUNS=3 | gates 120/120 PASS, VIOLATION 0, floor 1.05x (explicit_exists), served 57/91 kernel-exact, served outside kernel-exact 0, routed 31 files 2.45x, all 40 2.00x, P2H_VERIFY 39/39, gen_lazy_inc identity 40/40, P3A certificates 39/39 ACCEPT (via=checkd 78, via=process 0, CKD_TIMEOUT 0) | run 2: 120/120, floor 1.00x, 55/91, 2.55x |
| 1a RUNS=3 | gates 39/39 PASS, VIOLATION 0, floor 1.00x, sum of medians 3.26x, FB gate 11/11, TV-EQ 14/14, proof check 19 match / 0 miss, P2H_VERIFY 13/13, gen_lazy_inc identity 12/12, P3A 13/13 ACCEPT (via=checkd) | 39/39, 1.00x, 3.01x |
| flags off vs 572cf8d, MODE=maint (main's t_cc and scripts against this tree's) | 5/5 SAME | 5/5 |
| flags off, MODE=same (this tree's t_cc on both sides) | 5/5 SAME except one log line on machine_failure_inversion: EXPORTCMP c_vs_py=DIFF_DAG DIFF_MAP on main's side, EQ on the tree's. accept.sh compares the C export with its own tree's Python exporter, and main's Python exporter is the unfixed one. This is the intended export change | 5/5 |
| fixtures | P2H fixtures rc 0, quantum 13/13 PASS, partial-stream rc 0 | same |
| joint tests | kernel/joint and kernel/joint_bounds rc 0 | same |

The served ids that differ from P4A's runs (explicit_exists #4 and #14, negated_evidence_merge #9,
py_acceptance_s10_t2 #85) are cost-gate routing decisions on programs whose export did not change. The changed
programs' served kernel-exact ids (machine_failure_inversion 4, raveninduction 1, raveninduction_implication 1) are
re-gated against the chainer: replay_vs_plain PASS in 3/3 rounds in the suite and in 1a, and 1a's proof check matches
all of their proofs (4, 1, 1). deductionrevision, flyingraven and test_forward_backward_compose serve nothing natively;
their gates pass 3/3. No note-derived content: the diff is code, scripts, a design doc and logs.

## 5. w2: the fixed closure against the chainer

### 5.1 Method

The chainer cannot be run "at budget B" on the production file without every earlier query's search warming its
store (the production b100 run answers q11, a single-query b100 run does not). So each query runs alone:
bench/sc1/p4b/w2_chain.sh writes p4b_q<i>_b<B>.metta = the production header + that one query with its budget
replaced, and runs it at B = 100, 500, 1000 and 2000 for all 14 queries, and at B = 4000 for the 8 queries whose answer
changed between 1000 and 2000 (cetta 40a16c29, timeout 1800 s, 6 GB address-space cap, two runs at a time).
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

From evidence w2/w2_table.tsv (5 significant digits here; the TSV has the full values). b4000 only for the 8 queries
whose answer changed between 1000 and 2000; q6 and q11 timed out there (rc 124, 1800 s). Main's DAG is MISSING on q11
b2000, q13 b2000 and q13 b4000; the fixed DAG on none.

| q | B | rc | s | chainer TV | main's DAG | fixed DAG | closure main | closure fixed |
|---|---|---|---|---|---|---|---|---|
| 0 | 100 | 0 | 6 | - | no answer | no answer | 0.99996/0.015075 | 0.99996/0.015075 |
| 0 | 500 | 0 | 19 | 0.99992/0.014180 | CONTAINED | CONTAINED | 0.99996/0.015075 | 0.99996/0.015075 |
| 0 | 1000 | 0 | 53 | 0.99992/0.014180 | CONTAINED | CONTAINED | 0.99996/0.015075 | 0.99996/0.015075 |
| 0 | 2000 | 0 | 183 | 0.99992/0.014180 | CONTAINED | CONTAINED | 0.99996/0.015075 | 0.99996/0.015075 |
| 1 | 100 | 0 | 6 | 0.99997/0.0015840 | CONTAINED | CONTAINED | 0.99996/0.016574 | 0.66399/0.081381 |
| 1 | 500 | 0 | 23 | 0.99996/0.018114 | CONTAINED | CONTAINED | 0.99996/0.016574 | 0.66399/0.081381 |
| 1 | 1000 | 0 | 79 | 0.99996/0.018114 | CONTAINED | CONTAINED | 0.99996/0.016574 | 0.66399/0.081381 |
| 1 | 2000 | 0 | 336 | 0.99997/0.018114 | CONTAINED | CONTAINED | 0.99996/0.016574 | 0.66399/0.081381 |
| 1 | 4000 | 0 | 1094 | 0.99997/0.018114 | CONTAINED | CONTAINED | 0.99996/0.016574 | 0.66399/0.081381 |
| 2 | 100 | 0 | 5 | - | no answer | no answer | 0.71755/0.88461 | 0.71755/0.88461 |
| 2 | 500 | 0 | 25 | 0.73799/0.097575 | CONTAINED | CONTAINED | 0.71755/0.88461 | 0.71755/0.88461 |
| 2 | 1000 | 0 | 108 | 0.62870/0.89996 | CONTAINED | CONTAINED | 0.71755/0.88461 | 0.71755/0.88461 |
| 2 | 2000 | 0 | 312 | 0.64053/0.56582 | CONTAINED | CONTAINED | 0.71755/0.88461 | 0.71755/0.88461 |
| 2 | 4000 | 0 | 995 | 0.66259/0.43977 | CONTAINED | CONTAINED | 0.71755/0.88461 | 0.71755/0.88461 |
| 3 | 100 | 0 | 4 | - | no answer | no answer | 0.71755/0.88472 | 0.71755/0.88472 |
| 3 | 500 | 0 | 23 | 0.75471/0.10565 | CONTAINED | CONTAINED | 0.71755/0.88472 | 0.71755/0.88472 |
| 3 | 1000 | 0 | 106 | 0.65240/0.89997 | CONTAINED | CONTAINED | 0.71755/0.88472 | 0.71755/0.88472 |
| 3 | 2000 | 0 | 327 | 0.66348/0.58691 | CONTAINED | CONTAINED | 0.71755/0.88472 | 0.71755/0.88472 |
| 3 | 4000 | 0 | 959 | 0.68430/0.46089 | CONTAINED | CONTAINED | 0.71755/0.88472 | 0.71755/0.88472 |
| 4 | 100 | 0 | 4 | 0.99999/0.0016164 | CONTAINED | CONTAINED | 0.99996/0.018331 | 0.99996/0.018331 |
| 4 | 500 | 0 | 16 | 0.99996/0.018331 | CONTAINED | CONTAINED | 0.99996/0.018331 | 0.99996/0.018331 |
| 4 | 1000 | 0 | 55 | 0.99996/0.018331 | CONTAINED | CONTAINED | 0.99996/0.018331 | 0.99996/0.018331 |
| 4 | 2000 | 0 | 119 | 0.99996/0.018331 | CONTAINED | CONTAINED | 0.99996/0.018331 | 0.99996/0.018331 |
| 5 | 100 | 0 | 4 | 0.99997/0.0018331 | CONTAINED | CONTAINED | 0.99996/0.018114 | 0.99996/0.018114 |
| 5 | 500 | 0 | 18 | 0.99996/0.018114 | CONTAINED | CONTAINED | 0.99996/0.018114 | 0.99996/0.018114 |
| 5 | 1000 | 0 | 65 | 0.99996/0.018114 | CONTAINED | CONTAINED | 0.99996/0.018114 | 0.99996/0.018114 |
| 5 | 2000 | 0 | 287 | 0.99996/0.018114 | CONTAINED | CONTAINED | 0.99996/0.018114 | 0.99996/0.018114 |
| 6 | 100 | 0 | 4 | - | no answer | no answer | 0.99998/0.025889 | 0.66399/0.081389 |
| 6 | 500 | 0 | 24 | 0.99997/0.017029 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.99998/0.025889 | 0.66399/0.081389 |
| 6 | 1000 | 0 | 122 | 0.76228/0.023192 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.99998/0.025889 | 0.66399/0.081389 |
| 6 | 2000 | 0 | 486 | 0.75474/0.024193 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.99998/0.025889 | 0.66399/0.081389 |
| 6 | 4000 | 124 | 1800 | - | timeout | timeout | 0.99998/0.025889 | 0.66399/0.081389 |
| 7 | 100 | 0 | 5 | 0.99997/0.0014021 | CONTAINED | CONTAINED | 0.99996/0.015446 | 0.99996/0.015446 |
| 7 | 500 | 0 | 17 | 0.99996/0.015446 | CONTAINED | CONTAINED | 0.99996/0.015446 | 0.99996/0.015446 |
| 7 | 1000 | 0 | 68 | 0.99996/0.015446 | CONTAINED | CONTAINED | 0.99996/0.015446 | 0.99996/0.015446 |
| 7 | 2000 | 0 | 134 | 0.99996/0.015446 | CONTAINED | CONTAINED | 0.99996/0.015446 | 0.99996/0.015446 |
| 8 | 100 | 0 | 4 | - | no answer | no answer | 0.71755/0.88526 | 0.71755/0.88526 |
| 8 | 500 | 0 | 22 | 0.84744/0.17533 | CONTAINED | CONTAINED | 0.71755/0.88526 | 0.71755/0.88526 |
| 8 | 1000 | 0 | 130 | 0.78380/0.89998 | CONTAINED | CONTAINED | 0.71755/0.88526 | 0.71755/0.88526 |
| 8 | 2000 | 0 | 257 | 0.79069/0.70485 | CONTAINED | CONTAINED | 0.71755/0.88526 | 0.71755/0.88526 |
| 8 | 4000 | 0 | 993 | 0.80353/0.60101 | CONTAINED | CONTAINED | 0.71755/0.88526 | 0.71755/0.88526 |
| 9 | 100 | 0 | 4 | 0.99999/0.012459 | CONTAINED | CONTAINED | 0.99999/0.080174 | 0.99999/0.080174 |
| 9 | 500 | 0 | 18 | 0.99999/0.080174 | CONTAINED | CONTAINED | 0.99999/0.080174 | 0.99999/0.080174 |
| 9 | 1000 | 0 | 55 | 0.99999/0.080174 | CONTAINED | CONTAINED | 0.99999/0.080174 | 0.99999/0.080174 |
| 9 | 2000 | 0 | 118 | 0.99999/0.080174 | CONTAINED | CONTAINED | 0.99999/0.080174 | 0.99999/0.080174 |
| 10 | 100 | 0 | 4 | - | no answer | no answer | 0.64951/0.058929 | 0.64951/0.058929 |
| 10 | 500 | 0 | 33 | - | no answer | no answer | 0.64951/0.058929 | 0.64951/0.058929 |
| 10 | 1000 | 0 | 100 | - | no answer | no answer | 0.64951/0.058929 | 0.64951/0.058929 |
| 10 | 2000 | 0 | 211 | - | no answer | no answer | 0.64951/0.058929 | 0.64951/0.058929 |
| 11 | 100 | 0 | 5 | - | no answer | no answer | noproof | 0.44998/0.054482 |
| 11 | 500 | 0 | 19 | 0.81788/0.0030997 | CONTAINED-SKELETON | CONTAINED-SKELETON | noproof | 0.44998/0.054482 |
| 11 | 1000 | 0 | 73 | 0.65026/0.029767 | CONTAINED-SKELETON | CONTAINED-SKELETON | noproof | 0.44998/0.054482 |
| 11 | 2000 | 0 | 323 | 0.71923/0.022648 | MISSING | CONTAINED-SKELETON | noproof | 0.44998/0.054482 |
| 11 | 4000 | 124 | 1800 | - | timeout | timeout | noproof | 0.44998/0.054482 |
| 12 | 100 | 0 | 4 | - | no answer | no answer | 0.70916/0.073765 | 0.70916/0.073765 |
| 12 | 500 | 0 | 24 | 0.37373/0.20938 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.70916/0.073765 | 0.70916/0.073765 |
| 12 | 1000 | 0 | 83 | 0.37495/0.20835 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.70916/0.073765 | 0.70916/0.073765 |
| 12 | 2000 | 0 | 139 | 0.67275/0.048650 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.70916/0.073765 | 0.70916/0.073765 |
| 12 | 4000 | 0 | 1653 | 0.67210/0.048744 | CONTAINED-SKELETON | CONTAINED-SKELETON | 0.70916/0.073765 | 0.70916/0.073765 |
| 13 | 100 | 0 | 5 | - | no answer | no answer | noproof | 0.66396/0.081316 |
| 13 | 500 | 0 | 39 | 0.57606/0.063768 | CONTAINED-SKELETON | CONTAINED-SKELETON | noproof | 0.66396/0.081316 |
| 13 | 1000 | 0 | 176 | 0.60069/0.065799 | CONTAINED-SKELETON | CONTAINED-SKELETON | noproof | 0.66396/0.081316 |
| 13 | 2000 | 0 | 244 | 0.62918/0.10626 | MISSING | CONTAINED-SKELETON | noproof | 0.66396/0.081316 |
| 13 | 4000 | 0 | 1325 | 0.62941/0.10730 | MISSING | CONTAINED-SKELETON | noproof | 0.66396/0.081316 |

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
  proof prints 0.738/0.098 at b500, 0.6287/0.89996 at b1000 and 0.6405/0.566 at b2000. q1's proof has 5 TVs at 5
  budgets (b100-b4000), and q2's 4 at b500-b4000 (0.43977 at b4000). Only the base rates can differ between those runs;
- q6, q11, q12 and q13 are CONTAINED-SKELETON: the printed fold elements include derived members;
- the witness TVs for q1, q2, q3 and q8 (fully CONTAINED) differ from the chainer's, and q11's witness is empty
  (fact-only base rates make that inversion inconsistent).

So on q1, q2, q3, q6, q8, q11, q12 and q13 the closure contains the chainer's proofs but not its values. The chainer
evaluates the same derivation with search-dependent base rates, and its answer is not monotone in the budget (q2's
confidence goes 0.098, 0.900, 0.566). No exporter memo can close that gap. It needs a base-rate model: either the
exporter's fold counts derived members (a fixpoint, because base rates feed the inversions that derive members), or
the contract declares fact-only base rates as part of its observation. The result report (evidence/p4b-2026-12-07/RESULT.md,
"Open") proposes it as a decision.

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

P4A's timing harness (p4a_timing.sh, RUNS=3, interleaved, under the bench lock; 9/9 outputs checked):

| arm | median | vs chainer b100 (19.3 s) | P4A |
|---|---|---|---|
| native, full-closure-interval, warm | 21 ms | 921x | 12 ms, 1,626x |
| native, full-closure-tv, warm | 14 ms | 1,382x | 9 ms, 2,167x |

Cold ledger: export (Cs) 503 / 469 ms; oracle + emit + replay (Vs) 41 + 76 + **1045** ms (interval) and 41 + 86 + 96 ms
(exact); lookup 2 ms; kernel 12 / 2 ms. Warm steps: t_cc lookup 3 ms, pln_kernel4 --serve-iv 12 ms, of which the eps
ladder search and printing take about 13 of the 17 ms cumulative (parse 1.9, exact evaluation 2.0).

**Slowest step: the replay of the interval certificate, 1.05 s, about two thirds of the cold path. P4A measured 307 ms.**
It scales with the certified nodes: 452 now, 202 before. The warm path's slowest step is the same per-node work in the
kernel's ladder search (12 ms, was 4).

**Proposed replacement: hash-cons the DAG at export.** The p4b memo rebuilds a key's node once per cut context, and
most rebuilds are structurally identical. Merging nodes with the same op, constants, label and children
(bench/sc1/p4b/p4b_hashcons.py, a post-hoc prototype) takes w2 from 2035 to 793 nodes. That is the same count as for
the literal exact-context DAG, as it should be. pln_kernel4 --exact values are bit-identical, and --serve-iv drops
from 17 to 13 ms. Replay, emit and the ladder all cost per node, so the cold verification should shrink roughly in
proportion. Not measured: the certificate binds the DAG bytes, so it needs a re-emitted certificate. Done inside both
exporters (a table from (op, constants, label, child ids) to node id, consulted in new()), it changes every export's
bytes, which makes it its own task with its own Py/C identity and flags-off run. Sharing also changes the influence
mass of shared nodes, so some certified intervals change: at 2^-13/2^-7, q10 becomes exact. The certificates remain
valid but are not byte-equal. P4A's cheaper step still applies on top: store each answer's accepted ladder index at
verification, so a warm request evaluates once instead of searching.
