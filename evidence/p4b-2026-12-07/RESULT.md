# t-2026-12-07-cettapack-sc-p4b-exporter-cycle: result

worker.protocosmopopos, 2026-12-08 (revision 1, after review 1)

## Summary

The order asked me to fix the exporter's cycle-cut memo in both exporters, and then to check whether the exporter's DAG
contains every proof the chainer finds on w2, so that the full-closure value is the chainer's limit. The fix is in,
and Python and C are byte-identical on 96 of the 97 corpus programs; the 97th fails in both, as on main. The rule: a
memoized node is reused only if every key whose edge was cut while building it is still on the demand stack, and no
key its proofs use is on the stack. So a node never reuses a cut made in another context, and never holds a proof that
repeats a goal on its path, which is what the chainer's cycle check admits. On every value it agrees with a
brute-force exact-context exporter: w2 14/14, corpus 96/96. Cycles are still cut and the export terminates. The
chainer proofs main's DAG lacks are now in the DAG: P4A's traced q11 proof from the production run, the q11 proof at
budget 2000 and the q13 proofs at budgets 2000 and 4000. On w2 the chainer gave 50 single-query answers: 44 at budgets 100-2000 (all 14
queries) and 6 at budget 4000 (the 8 queries still changing at 2000; q6 and q11 hit the 30-minute limit at 4000 without
an answer). The fixed DAG contains the derivation of every one of them, 0 missing: 36 fully, and 14 (on q6, q11, q12
and q13) as derivation only, because there the chainer's base-rate folds include derived members (see below). The
answers were still changing at 4000, so "until it stops changing" was not reached. P4A's checks hold on the fixed DAG: both
certificates 14/14 contained, the replayer accepts both, and the seeded bad bounds are rejected. Suite and 1a
acceptance pass: floor 1.05x and 1.00x, served 57/91, 0 wrong. Outside w2, the export change alters node counts only,
never a value or a proof.

The answer to the order's question is: containment yes, limit only partly. The closure equals the chainer from budget
500 on for q0, q4, q5, q7 and q9: the DAG evaluates the chainer's own proof to the chainer's TV bit for bit. On q1,
q2, q3, q6, q8, q11, q12 and q13 the chainer's values move with the budget even when the proof text stays the same
(q2: confidence 0.10, then 0.90, then 0.57). That is a base-rate gap, not a cycle gap. The chainer's base rates are
FoldAll folds over whatever members its search has derived so far, while the exporter folds over facts only. No memo
fix can close that. It needs a decision (section "Open"), and until then full-closure values on those queries are the
DAG's, with fact-only base rates. The slowest step is now the interval replay (1.05 s cold; the DAG grew 474 -> 2035
nodes). Hash-consing at export would take it to 793 nodes with bit-identical values.

## Revision 1 (review 1)

- Finding 1 (b4000 claimed, not in the evidence, template tokens left in): the b4000 runs were still running in
  scratch when I posted, and I posted the report with its b4000 placeholders unfilled. That was my error. They have now
  finished and are in the evidence (w2/chain/q*_b4000.*, w2/contain, and the regenerated w2_table.tsv, w2_witness.tsv,
  w2_tvdrift.txt; the rows below 4000 are unchanged byte for byte). Results: q1, q2, q3, q8 CONTAINED, q12 and q13
  CONTAINED-SKELETON, q6 and q11 timed out at 1800 s. Main's DAG misses q13 at 4000 too. The Summary, item 2 and Limits
  now state only what ran; no template tokens remain. The design doc no longer says every query ran at 4000, and its
  dangling references to sections 8.2 and 9 are fixed (the w2 table is now in 5.3).
- Finding 2 (acceptance 2 holds only as derivation containment on q6, q11, q12, q13): agreed. The Summary now gives the
  split, 36 fully and 14 derivation only, instead of "contains every proof". The base-rate decision stays open for cos.
- The review text I received was cut off after finding 2. If it had further findings, I have not seen them.

## Details

Branch hive/t-2026-12-07-cettapack-sc-p4b-exporter-cycle in wt/p4b, from cettapack main 572cf8d. P4A was merged as PR
#41, so there is no Supersedes line. Design and full tables: docs/p4b-exporter-cycle.md. Evidence:
evidence/p4b-2026-12-07/ (README.md: builds, commands, sanity-gate ledger). Commits: b9b067b (first rule),
d19b1b7 (exact rule), 4ced458 (final rule; the acceptance chain ran on it), 533a49e/1a2f2be (evidence tooling only),
then docs and evidence. ProtoMegaBot2's bench/sc-fe and route1a.sh are untouched.

### Item 1: the fix (export_kb3.py, cpx_exp.c)

Memo entry per build of a key: D = busy keys its construction cut (a cut inside a skipped derivation counts), U =
keys of the node() results its sources hang on. It is reused only if D is a subset of busy and U is disjoint from busy.
The design doc (2.2) argues that a rebuild would then give the same proof set. Rules tried, on w2:

| rule | nodes | values vs literal exact context |
|---|---|---|
| main (by key) | 474 | q1, q6, q11, q12, q13 differ |
| reuse if D <= busy (the order's minimal reading) | 2691 | q12 differs: keeps a goal-repeating proof (c ...826 vs ...789) |
| literal exact context, busy & visited = D (diagnostic, bench/sc1/p4b/p4b_exactctx.py) | 2406 | - |
| final | 2035 | equal 14/14 |

I chose the final rule because it is the one that matches the chainer's cycle semantics; the minimal reading leaves
the opposite fault in place (uncut nodes reused under their own ancestors). Py vs C (p2c_cmp.sh, 97 corpus entries):
96/97 BYTE_EQ before and after; test_backward_open_query_results fails in both (C: CPX_MEMORY_LIMIT, as on main).
Termination: every node() call either returns at once or pushes its key on a stack that only grows along the
recursion; cycles are still cut. Cost: a key may be rebuilt once per context. w2's Python export goes from 3.2 to 6.7 s;
C stays below 1 s.

### Item 2: w2 against the chainer (acceptance 2)

Single-query programs (the production header + one query, its budget replaced), budgets 100, 500, 1000, 2000 for all
14, and 4000 for the 8 whose answer changed between 1000 and 2000 (q1, q2, q3, q6, q8, q11, q12, q13; 30-minute limit,
6 GB address-space cap, two at a time, as for the other budgets). Containment is
structural (p4b_contain.py, proof_proto2's proof forms). A witness mode restricts the DAG to the chainer's proof and
evaluates it.

| | runs | main's DAG | fixed DAG |
|---|---|---|---|
| chainer answers (b100-b2000) | 44 | 42 contained (32 fully, 10 derivation only), **2 MISSING (q11 b2000, q13 b2000)** | **44 contained** (32 fully, 12 derivation only), 0 missing |
| production run b100 (14 queries in one file) | 6 answers (q1, q4, q5, q7, q9, q11) | 5 contained, **q11 MISSING** (P4A's traced proof) | 6 contained (q11: derivation only) |
| no chainer answer | 12 (q10 at every budget; q0, q2, q3, q6, q8, q11, q12, q13 at b100) | - | - |
| chainer answers b4000 (q1, q2, q3, q8, q12, q13) | 6 | 5 contained (4 fully, q12 derivation only), **q13 MISSING** | **6 contained** (4 fully, q12 and q13 derivation only), 0 missing |
| b4000 timeouts (q6, q11) | 2 | rc 124 at 1800 s, peak 3.3 / 3.0 GB, no answer printed | - |

In total 64 single-query runs: 50 answers, 12 without an answer, 2 timeouts. At b4000 the answers still change: q1, q2,
q3 and q8 print the same proof text as at b500-b2000 with yet another TV (q1: 5 TVs over 5 budgets; q2, q3, q8: 4 over
4), and q12 and q13 print a proof not seen at lower budgets (w2/w2_tvdrift.txt). Closure values do not depend on the
budget (w2/w2_table.tsv).

q1, q2, q11 and q13 shown explicitly (fixed DAG; chainer TV / closure value / witness TV):

| q | b | chainer TV | contained | witness TV (the chainer's proof in the DAG) | closure |
|---|---|---|---|---|---|
| 1 | 500 / 1000 / 2000 / 4000 | .99996446/.0181136, .99996443/.0181136, .99996505/.0181136, .99996537/.0181136 | yes, fully | .99995729/.0165737 | .66398530/.0813808 |
| 2 | 500 / 1000 / 2000 / 4000 | .7380/.0976, .6287/.89996, .6405/.5658, .6626/.4398 (one proof text) | yes, fully | .99995100/.0216487 | .71755070/.8846137 |
| 11 | prod b100 | .6777/.0295 | main MISSING, fixed: derivation | - | main: no proof; fixed .44998/.05448 |
| 11 | 500 / 1000 / 2000 | .8179/.0031, .6503/.0298, .7192/.0226 | derivation (main MISSING at 2000) | b2000 .67767/.02951 | .44998295/.0544816 |
| 13 | 500 / 1000 / 2000 / 4000 | .5761/.0638, .6007/.0658, .6292/.1063, .6294/.1073 | derivation (main MISSING at 2000 and 4000) | empty | .66396260/.0813160 (main: no proof) |

Where the closure is the limit: q0, q4, q5, q7 and q9 from b500 on. The chainer's TV equals the witness TV and the
closure bit for bit (w2/w2_witness.tsv), and the answer is stable through b2000 (these five were not run at 4000). The exception, on q1, q2, q3, q6, q8,
q11, q12 and q13, is base rates. The proof text does not show which base rates a by/mii step used, and the same text
is printed with different TVs at different budgets (w2/w2_tvdrift.txt: q1 has one proof with 5 TVs across 5 budgets,
q2 one proof with 4). Where the text does show them ((inverted N with PA PB)), the chainer's folds include derived
members, e.g. (foldall-proof inh_much (by note1_impl mem_watchdog) (by note1_impl mem_with)), and the exporter's are
fact-only. That is why those runs are "derivation only". So the DAG holds the chainer's proofs, but it evaluates them
with fact-only base rates. The chainer's answer is not monotone in the budget, so it has no limit that a fixed DAG
could equal. q10: the chainer finds no proof alone up to b2000, while the closure has one. P4A's earlier sweep, from
another run setup, found the closure's value at b500-b1000. This is noted, not explained further.

### Item 3: P4A's certificates on the fixed DAG (acceptance 3)

Chain run (p4a_serve.sh cold with foreground verification): interval certificate 14/14 contained (oracle), 452
certified nodes, 0 empty roots (q11 and q13 now have values), replayer ACCEPT; exact certificate 14/14 bit-exact, 2035
nodes, ACCEPT; warm requests equal cold; forced bad certificate rejected (IV_NOT_CONTAINED). Seeds (seed 20261210): 34
of 17 kinds; empty_flip has no target now. 34/34 rejected, 33 with the expected reason. tau_lowered on q12 is
rejected as MASS_UNDERSTATED, a genuine second violation: lowering tau adds live paths, so the recorded influence is
understated. Nulls 2/2 accepted. Budget table: 8 intervals at 2^-13/2^-7 (P4A: 3).

### Item 4: regression (acceptance 1 and 4)

Python export, main vs this branch, over the corpus: 84 unchanged, 1 fails both, 12 changed. The changed ones are
deductionrevision, flyingraven, machine_failure_inversion, raveninduction and raveninduction_implication_pettachainer
(each in the suite and in 1a), test_forward_backward_compose, and w2. Except w2, every value (pln_kernel3,
pln_kernel4) and every proof text (proof_proto2) is identical: the extra nodes are cut-context rebuilds that come out
the same (exporter/regress.tsv; raveninduction 6 -> 7 is traced in the doc). Kernel-exact ids of changed programs that
the router serves (machine_failure_inversion 4, raveninduction 1, raveninduction_implication 1): re-gated against the
chainer, PASS in 3/3 rounds in the suite and in 1a, and 1a's proof check matches them.

| check | result |
|---|---|
| pilot | direct ACCEPT, forced bad certificate rejected |
| suite RUNS=3 | gates 120/120 PASS, VIOLATION 0, floor 1.05x, served 57/91, 0 served outside kernel-exact, routed 31 at 2.45x, all 40 at 2.00x, P2H 39/39, GENINC 40/40, P3A 39/39 ACCEPT (checkd 78, process 0, CKD_TIMEOUT 0) |
| 1a RUNS=3 | gates 39/39 PASS, VIOLATION 0, floor 1.00x, 3.26x, FB 11/11, TV-EQ 14/14, proof 19/0, P2H 13/13, GENINC 12/12, P3A 13/13 |
| flags off vs 572cf8d | maint 5/5 SAME; same 5/5 SAME, but machine_failure_inversion's log line EXPORTCMP is DIFF on main's side and EQ on the tree's: accept.sh compares the C export with its own tree's Python exporter. That is the intended change |
| fixtures, joint | P2H fixtures, quantum 13/13, partial stream, joint, joint_bounds: pass |

Served ids that differ from P4A's runs (explicit_exists #4 and #14 and two others) come from cost-gate routing on
programs whose export did not change. No note-derived content: the diff is code, scripts, a design doc and logs.

### Item 5: slowest step

Warm w2 answers: 21 ms (interval) and 14 ms (exact) against 19.3 s for the chainer at b100, so 921x and 1,382x (P4A:
12 and 9 ms). Cold: export 0.5 s, oracle + emit 0.12 s, **replay 1.05 s** (P4A 0.31 s). The replay is the slowest
step and grows with the certified nodes (452 vs 202). Replacement: hash-cons the DAG inside both exporters, by (op,
constants, label, children). The prototype bench/sc1/p4b/p4b_hashcons.py takes w2 from 2035 to 793 nodes with
bit-identical values, and --serve-iv from 17 to 13 ms. It changes every export's bytes and some interval outcomes, so
it is its own task. P4A's "store the accepted ladder index at verification" applies on top.

### Open (decision for cos)

1. Base rates. The full-closure contract's values on q1, q2, q3, q6, q8, q11, q12 and q13 are exact for the DAG with
   fact-only base rates, and the chainer's are not. Options: (a) declare fact-only base rates in the
   full-closure observation (the chainer is then not the reference on those queries); (b) give the exporter a
   base-rate fixpoint over derived members (a modelling task, and the chainer's own value is budget-dependent, so it
   needs its own definition of the limit); (c) refuse full-closure on programs whose base-rate concepts have
   derived members. My recommendation: (c) now, (a) or (b) as a decision.
2. Hash-consing at export (item 5), as a task.

### Limits

- Containment is structural, with the proof forms proof_proto2.py renders. (ctx proof K) matches any hyp leaf.
- b4000 was run only where b1000 and b2000 differ (q1, q2, q3, q6, q8, q11, q12, q13). Of those 8, q6 and q11 did not
  finish within the 1800 s limit used for every budget (rc 124; peak 3.3 and 3.0 GB). I did not rerun them with a longer
  limit: their b2000 runs took 486 s and 323 s, a rerun would need well over an hour each on the shared host, and their
  b100-b2000 runs are already contained. So q6 and q11 have no b4000 answer to check. The 6 that finished still
  changed at 4000; budgets above 4000 were not run. Containment is checked up to the last answer each query printed,
  not at a budget where the chainer has converged, and the chainer may not converge at all (its values are not
  monotone in the budget).
- An earlier q0 b4000 run (started before the b4000 query filter, killed by hand at 153 s) is not a result and is
  not in the tables (w2/chain/killed/README).
- The production-file chainer run is P3B's b100 output; single-query runs are not comparable to it at b100 (the
  production run warms the store across queries).
- Timing on a shared host (load 3-5), RUNS=3.
- Not pushed: this host has no GitHub credentials (as for P4A); the branch is committed locally.
