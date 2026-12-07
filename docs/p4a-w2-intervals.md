# P4A: w2 answered natively under a full-closure observation contract, with certified intervals

Task t-2026-12-07-cettapack-sc-p4a-w2-intervals (revised plan, Phase 4 (a)-(c); exit tests 1 and 2; the scale test is a
later task). Branch hive/t-2026-12-07-cettapack-sc-p4a-w2-intervals from cettapack main 33f6af8 (P3B merged).
Evidence: evidence/p4a-2026-12-07/ (README.md: commands, builds, sanity-gate ledger; RESULT.md: the report).
P3A/P3B's designs (docs/p3a-certificates.md, docs/p3b-coverage-fixtures.md) still hold; this document lists what P4A adds.

## 1. What changed, in one table

| order item | where | what |
|---|---|---|
| 1 contract | bench/sc1/contracts/p2h_decl.py, bench/sc1/cpx/cpx_cache.c (t_cc), bench/sc1/p4a/p4a_serve.sh | two opt-in observation contracts in P2H's vocabulary, observation:full-closure-tv and observation:full-closure-interval (with eps_s, eps_c); in decl.json and the key; checked at load; served only with P4A_W2=1 |
| 2 intervals | bench/s1/kernel/pln_kernel4.c, p4a_iv.h | the P4A evaluator: influence-mass pruning, outward-rounded interval arithmetic, the composed bound, a per-answer budget |
| 3 replayer | bench/sc1/cert/p3a_replay.py (p4a_check), p3a_emit.py | interval certificates in the P3 format, recomputed by the stdlib replayer with exact rationals |
| 4 kernel | bench/s1/kernel/pln_kernel4.c | "no proof" propagates through M, C, V, W, U; X and R skip empty proofs and are empty when all are |
| 5 FIFO | bench/sc1/accept/accept_p2f.sh ckd_call | a timeout on the long-lived checker's answer, with fallback to a fresh process |
| 6 slowest step | pln_kernel4.c | the per-request budget search; replaced by a binary search |

## 2. The observation contracts (item 1)

A program opts in with its override file (NAME.decl next to NAME.metta, P2H's mechanism):

    contract observation:full-closure-interval        contract observation:full-closure-tv
    eps_s 0x1p-13                                     (no eps lines)
    eps_c 0x1p-7

- **Observation.** For each query of the program, in program order, the full-closure answer of its statement (section
  3): the TV, or a certified interval [s_lo, s_hi] x [c_lo, c_hi] that contains it, or "no proof". Proof terms and the
  program's other printed output are not part of the observation. The served lines are
  (full-closure qN STMT (STV s c)), (full-closure-interval qN STMT (STV-interval s_lo s_hi c_lo c_hi)) or (... ()),
  decimals that round-trip to the certified doubles.
- **Declaration and key.** p2h_decl.py and t_cc's C derivation both read eps_s/eps_c and write them verbatim into
  decl.json ("p4a": {"eps_c", "eps_s"}) and into the manifest summary ("p4a_eps"); a pack without these lines has
  exactly P2H's bytes. The override file's sha is the key component decl, so a changed budget is a new key. The two
  derivations agree byte for byte (P2H_VERIFY OK on every contract-test pack).
- **Load check** (t_cc p2h_covers, mirrored by p2h_decl.py covers): a full-closure observation is covered only by the
  same declaration. It is not a projection of the chainer's ordered stream (the chainer prints budgeted values, not the
  closure), so P2H's rule "ordered-stream covers every observation" does not apply to it. The interval contract needs
  both eps in (0, 1] (else REFUSED p4a:eps-invalid) and a nonnegative weight domain, counting or bool (else
  p4a:mass-pruning-needs-nonnegative-weight); eps on the exact contract is refused (p4a:eps-on-exact-contract). In the
  router's context (require ordered-stream) a declaring pack is REFUSED and runs on the chainer.
- **Served path.** bench/sc1/p4a/p4a_serve.sh PROGRAM CACHE. Without P4A_W2=1 it runs the chainer on the program and
  nothing else. With it: t_cc cc --decl --require <the declared contract> --use closed --replay CACHE/p4a/NAME.cert.json.
  HIT means the signature hit and that the accepted certificate is the stored one: pln_kernel4 answers. On a MISS t_cc
  builds the pack with its in-process C export, pln_kernel4 answers, and the verification runs (in the background by
  default): the oracle (section 6), the certificate (p3a_emit.py) and its replay (p3a_replay.py, --coverage all). Only
  ACCEPT puts the certificate (t_cc put), so no request is served warm from a pack whose certificate was not accepted
  (P4A_FORCE_BADCERT=1 shows the drop). REFUSED or ERR runs the chainer.
- **Default unchanged.** No suite or 1a program has a P4A override; the router (accept_p2f.sh) never asks for a
  full-closure contract; with P2F_EDIT unset nothing of P2H, P3A, P3B or P4A runs (flags-off identity vs 33f6af8).

## 3. The exact full closure (item 4)

**Definition.** The full-closure value of a query is what pln_kernel4 --exact computes on the pack's demand DAG (the
kb.dag t_cc's C export builds, byte-identical to export_kb3.py's): pln_kernel3's ops, formulas (tvf3.h, a bit-exact port
of tv_formulas.metta) and fold orders, with "no proof" propagating:

| op | pln_kernel3 | pln_kernel4 |
|---|---|---|
| M, C | modus ponens on the child's stored TV even when the child is empty | empty child -> empty |
| V, W | inconsistent inversion -> empty; else MP on the child even if empty | inconsistent -> empty; empty premise -> empty |
| U | inconsistent -> empty | an empty rate child or premise -> empty; inconsistent -> empty |
| X | max confidence over all children, empty ones included (as (0, 0)) | over the non-empty children; none -> empty |
| R | revision fold over all children | over the non-empty children; none -> empty |
| A B O P F J G | | unchanged (J, G already propagated) |

A rule over a premise that has no proof produces nothing: CTVInversionFormula yields (empty) and the chainer's rule does
not fire (P3B found the kernel serving e.g. M = (0, 0.000518) where the chainer has no proof). Below a node with no
empty child the two kernels compute the same bits. Measured (evidence zero_change.tsv): all 131 answers of P3B's
certificates (the 52 suite/1a router packs, w1/w3/w4, brag) are bit-identical; over every query root of those packs and
w2 (226), the only changes are w2 q1, q11 and q13, each with an empty child below. The router itself serves from the
in-process kernel (unchanged; P3A's t_cert witness): a router certificate over an empty child was already rejected.

**Structural emptiness.** On the supported ops (L M C V W X with constants in [0, 1]) emptiness depends only on the
constants: an inversion is consistent or not from its constants, an empty premise propagates, X is empty iff all its
children are. pln_kernel4 --check confirms this equals the evaluated emptiness on all 474 w2 nodes; the interval
evaluator and the replayer use it to know a pruned sub-DAG's emptiness without evaluating it.

**w2 under this definition**: 12 queries have a value, q11 and q13 have no proof. A no-proof answer is answered natively
as a certified empty answer: the replayer recomputes the root's emptiness from the DAG and the oracle agrees.

**Is it the budget -> infinity limit of the chainer?** Only where the DAG contains every proof the chainer can find.
X keeps the most confident proof, so if the DAG held every chainer proof, the closure's confidence would bound the
chainer's at every budget. Against the S2 budget sweep (W2_BUDGET.md, information only, never an oracle) and the b100
run, that holds for 10 queries and fails for 4:

| q | closure (pln_kernel4) | chainer b100 / b500 / b1000 / b2000 (s/c) | consistent with "closure = limit"? |
|---|---|---|---|
| 0 | .9999565/.0150750 | empty / .9999214/.0141805 / same / same | yes (closure c >= chainer c) |
| 1 | .9999573/.0165737 | .99997/.00158 / .9999645/.0181136 / same / .9999651/.0181136 | **no**: chainer c .01811 > .01657 |
| 2 | .7175507/.8846137 | empty / .6995/.1082 / .7128/.9022 / - | **no**: chainer c .9022 > .8846 |
| 3 | .7175511/.8847177 | empty / .7187/.1175 / .6836/.4656 / - | yes |
| 4 | .9999603/.0183305 | .99999/.00162 / = closure / = closure / = closure | yes (equal from b500) |
| 5 | .9999626/.0181138 | .99999/.00371 / = closure / = closure / - | yes |
| 6 | .9999774/.0258889 | empty / .9999656/.0180651 / same / .7547/.0242 | yes |
| 7 | .9999565/.0154464 | .99998/.00302 / = closure / = closure / - | yes |
| 8 | .7175533/.8852565 | empty / .8250/.1963 / .8119/.5322 / - | yes |
| 9 | .9999917/.0801738 | .999997/.0206 / = closure / = closure / - | yes |
| 10 | .6495099/.0589291 | empty / = closure / = closure / empty | yes (the b2000 empty is the chainer's) |
| 11 | no proof | .6777/.0295 / .6547/.0293 / .6544/.0296 / - | **no**: the chainer has a proof |
| 12 | .7091613/.0737646 | empty / .6907/.0469 / .6941/.0466 / - | yes |
| 13 | no proof | empty / .5737/.0596 / .6299/.1288 / - | **no**: the chainer has a proof |

q11 is traced: the chainer's proof is inverted inh_panel <- by inh_soil <- by inh_telescope <- by inh_much <- mii
mem_savings. In the DAG, c_fermentation (node 397) lacks the child "by ii:inh_soil". The exporter built node 397 while
demanding c_soil (398 inverts c_fermentation), so c_soil was on the demand stack and the edge c_soil -> c_fermentation was
cut as a cycle; the memo then reused that cut node under c_panel (405), where c_soil is not on the stack. q1, q2 and q13
were not traced; their values fail the same domination test. **So the full-closure value is exact for the DAG the
exporter builds, and that DAG under-approximates the chainer's proof space on 4 of the 14 w2 queries.** Fixing it is
an exporter change (memoize only nodes whose sub-DAG did not cut a cycle, or SCC-aware tabling), in both export_kb3.py
and cpx_exp.c; it is outside this order and is the first open item of the report.

## 4. The interval evaluator and its certificate (item 2), specification p4a-iv-1

**4.1 Values.** A node's value is "empty", an exact point (s, c), or a box [s_lo, s_hi] x [c_lo, c_hi] of doubles.
Exact nodes are computed by the exact kernel's own formulas and compared bit for bit. Boxes appear only above pruned
nodes.

**4.2 Rounding.** dn(x) / up(x): the nearest double below / above the exact result of one operation on doubles
(pln_kernel4: TwoSum and the fma residual, then one nextafter; the replayer: exact rationals, then the nearest double
outward). *Lemma 1 (enclosure).* The kernel computes RN(x op y). RN, dn and up are monotone and dn(z) <= RN(z) <= up(z).
If the kernel's double inputs lie in the input intervals, evaluating the same expression tree with dn at the lower and
up at the upper end (each occurrence of a variable taken independently; all products here have nonnegative operands
and all divisors are positive) gives an interval containing the kernel's double result, by induction over the tree.
So the boxes enclose the exact kernel's floating-point values, not only the real-number formula.

**4.3 Modus ponens over a box** (M, C, V, W; the branch TVs P = (p, pc), N = (n, nc) are constants: from the node's
parameters for M, from IMPLCTV for C, from CTVInversionFormula for V and W, computed bit-exactly as the kernel does).
- Strength: the kernel computes RN(RN(p*a) + RN(n*RN(1-a))). *Lemma 2.* For doubles p, n, a in [0, 1] it is within
  3u + 4u^2 < 4u = 2^-51 of the real p*a + n*(1-a) (u = 2^-53): each of the four roundings has relative error <= u and
  every intermediate is <= 1. The real value is affine in a, so its range over [a_lo, a_hi] is at the two ends; the box
  is [dn(min(f_dn(a_lo), f_dn(a_hi)) - 2^-51), up(max(f_up(a_lo), f_up(a_hi)) + 2^-51)], clipped to [0, 1] (Lemma 3).
- Confidence: ideal-mp-confidence (tv_formulas.metta L47-60) by Lemma 1 over the box, with three tightenings that keep
  the enclosure: sB is the strength box above, as*as and (1-as)*(1-as) use the monotone square, and the strength input
  is cut into K = 32 equal pieces (the same double cut points in kernel and replayer) whose results are joined.
- *Lemma 3 (range).* On supported sub-DAGs (constants in [0, 1]) every kernel strength and confidence is in [0, 1]:
  RN(p*a) <= a and RN(n*RN(1-a)) <= RN(1-a) for p, n <= 1, and RN(a + RN(1-a)) = 1 for every double a in [0, 1]
  (exact for a >= 1/2 by Sterbenz; otherwise the sum is within 2^-54 of 1 and rounds to 1); branch strengths are
  clipped by HNEG and the inversion; confidences come from conf_from_var (<= 1) or the constants. So [0, 1] x [0, 1]
  encloses any pruned node.

**4.4 Max confidence over boxes** (X). The chosen proof is the first non-empty child with the strictly greatest
confidence. With every child's emptiness known (structural) and every non-empty child enclosed, let m = the largest
confidence lower bound. The chosen proof has c >= m and is one of the children with c_hi >= m, so it lies in the hull
of those children's boxes, with c in [m, max c_hi]. The hull's strength width beyond the widest candidate is the
node's *hull excess* w_X (candidate widths rounded down, the excess rounded up).

**4.5 Pruning by influence mass.** The influence mass of a node u of the answer's sub-DAG is
iota(u) = sum over its paths to the root of the product of the strength gains along the path, with gain |p - n| for
M, C, V, W (the derivative of p*a + n*(1-a) in a; constant because the branches are) and 1 for X; computed top-down,
rounded up (kernel) or exactly (replayer). It is nonnegative and depends only on constants. A node is pruned when
iota(u) <= tau, it is not the root or a leaf, it is not structurally empty, and its sub-DAG is supported; it is replaced
by [0, 1] x [0, 1] and its sub-DAG is not evaluated (nor certified). Children of a structurally empty node are dead (no
value reaches the root through it).
*Why influence and not an evidence count.* In w2 every node with several proofs is an X (max confidence). A pruned proof
can change an X only by winning, and its confidence cannot be bounded without evaluating its sub-DAG: static ceilings
from a node's own constants are about 0.9 (measured in the prototype, scratch/p4a/proto2-4.py), because a chain whose
strength is near 1 keeps a high confidence whatever its input. A count-based rule would prune nothing (or everything).
The influence mass is cheap, nonnegative, and is exactly the first-order term of the composed bound.
**Weight domain.** Masses are summed as an upper bound of effects, which needs nonnegative weights: the interval
contract is refused at load for a weight other than counting or bool, and the replayer refuses pruning in such a pack
(MASS_DOMAIN). Every PLN pack is counting.

**4.6 Budget and composition.** eps = (eps_s, eps_c) per answer, from the declaration. For tau = 2^-k the answer has
pruned mass M_p = sum of iota over pruned nodes and the composed strength bound

    E_s = M_p + sum over X box nodes of iota(X) * w_X + 2^-48 * sum over MP box nodes of iota(v) + C * n^2 * w^2,  C = 0.

*Theorem.* The root's strength width is <= E_s. Induction over the evaluation order: an MP box node has width <=
gain * (its child's width) + 2^-48 (the 2 x 2^-51 slack of Lemma 2 plus at most 2 ulps of directed rounding per end,
ulp <= 2^-52 on [0, 1]); an X box node has width = (widest candidate) + w_X by definition; a pruned node has width <= 1.
Unrolling, every local term reaches the root multiplied by a gain product of one path, bounded by iota (a sum over all
paths, which also bounds the max at X). The general composition rule of the plan is Sigma width + O(n^2 w^2); the
second-order term comes from operations whose output is a product of approximated inputs: for a product of n inputs in
[0, 1] each perturbed by at most w, |prod(s_i + d_i) - prod s_i| <= (1 + w)^n - 1 <= nw + (e/2)(nw)^2 for nw <= 1
(e^x - 1 - x <= (e/2) x^2 on [0, 1]), so C = e/2 for And-type ops. P4A prunes only through L, M, C, V, W, X, where the
gains are constants and the X hull is additive, so there is no second-order term: C = 0 is certified and the replayer
rejects any other value for this op set. For the confidence there is no a-priori composition: ideal-mp-confidence is
not nonexpansive (local gain about 1.08 measured on w2 chains), so the confidence interval is the box itself and the
budget is checked on its width.
**Ladder.** pln_kernel4 takes the largest tau = 2^-k (k = 1..60) with E_s <= eps_s, M_p <= eps_s (the budget) and
c-width <= eps_c; k = 0 (no pruning) when none prunes anything or none meets the budget. Since pruning shrinks with k,
"meets the budget or prunes nothing" is monotone in k, and a binary search finds the same k as the scan (item 6; output
identical to the scan for five budgets on w2).
**And, Fréchet.** w2 has no conjunction. For this observation a conjunction's value is AndFormula's independence
product of its inputs, so the product of enclosing boxes encloses it whatever the inputs' correlation; Fréchet bounds
[max(0, a + b - 1), min(a, b)] are the right enclosure of the probability of a conjunction under unknown dependence, i.e.
for the interval-andor contract (I/J ops, tvi3.h). P4A pruning does not admit A or I nodes, so no conjunction appears
in a P4A certificate; adding them is the scale test's business (w4 is And-heavy).

**4.7 The certificate** (P3 format, cert.json). Pack: metric 'full-closure interval float64 outward-rounded p4a-iv-1',
eps {s, c} (hex), the contract, p4a {spec, K, ladder, semantics empty-propagate}. Per answer: kind E/X/I, the certified
interval iv (hex), the exact tv for kind X, p4a {k, tau, mass, E_s, C, rho0, nprune, nbox}, the references served (the
printed interval) and oracle (the exact closure value), chainer_b100 as information. Per live node: p4a_kind P/E/X/B,
iota, the exact witness (X) or the box (B); pruned nodes list their children (DAG binding) but their sub-DAGs are absent.
Exact-contract packs keep P3's format with the propagate semantics (14/14 answers, 474 nodes).

## 5. The replayer (item 3)

bench/sc1/cert/p3a_replay.py, still standard library only (now also math and fractions). Its default semantics is now
the fixed kernel's (--empty-proofs propagate); P3A's strict semantics stays as --empty-proofs reject; every router, w1,
w3, w4 and brag certificate is accepted under both. For a full-closure pack the required references are served and
oracle; a chainer value is never compared. For an interval certificate (p4a_check), from kb.dag and the certificate:
1. the ladder value tau = 2^-k (PRUNE_RULE otherwise);
2. supported sub-DAGs and structural emptiness from kb.dag; the influence masses in exact rationals; the live set and the
   pruned set under tau; the certified node set must equal the live set (PRUNE_RULE);
3. every live node recomputed: exact nodes bit for bit with P3's functions and side conditions, boxes with its own
   outward arithmetic (exact rationals, then the nearest double outward); a certified box must contain the recomputed
   one (IV_NOT_CONTAINED); the certified influence must be >= the recomputed one (MASS_UNDERSTATED);
4. pruned mass: recomputed <= certified <= eps_s (MASS_UNDERSTATED, MASS_OVER_BUDGET); weight domain (MASS_DOMAIN);
5. composed bound: certified E_s >= the recomputed sum, E_s <= eps_s, C = 0 (COMPOSED_BOUND, EPS_EXCEEDED), and the
   recomputed root width <= E_s (COMPOSITION_FALSE);
6. the answer: kind and emptiness, the certified interval contains the recomputed root box, its widths <= eps
   (EPS_EXCEEDED), the pack's eps equal to the declaration's (EPS_MISMATCH), served equal to the certified interval,
   oracle inside it (ORACLE_OUTSIDE);
7. coverage (--coverage all: every DAG query) and the P3A/P3B checks (hashes, signature, deps, rules, scopes, DAG binding).
Independence: P3A's check (static imports, an audit hook on a real replay, shared-code comparison) now also compares
with pln_kernel4.c and p4a_iv.h.

## 6. The oracle and the seeds

bench/sc1/p4a/p4a_oracle.py: the exact closure by pln_kernel4 --exact (float.hex per query), and the check that each
certified answer contains it (exact answers bit for bit, empty answers empty). It is separate from the replayer, which
only compares the oracle reference the certificate carries. bench/sc1/p4a/p4a_seeds.py: 18 kinds of bad bounds made from
the real w2 certificate, each re-hashed to be self-consistent (narrowed 1 ulp, raised lower bound, swapped s/c, inner box
narrowed, the oracle point substituted, mass over budget, mass or influence understated, a node above the threshold
claimed pruned, tau lowered, tau off the ladder, a pruned record dropped, Sigma width understated, C changed, eps
understated, interval wider than eps, oracle outside, a no-proof answer given a value), plus two null controls. The
"independence product substituted for Fréchet" seed of the guidance has no target here (no conjunction, 4.6).

## 7. The FIFO timeout (item 5)

accept_p2f.sh ckd_call: the request line is written through a read-write open of req.fifo (never blocks, even with no
daemon reading); a detached watchdog writes TIMEOUT into the response FIFO after P3B_CKD_TMO seconds (default 30); on
TIMEOUT the FIFO is removed (a late answer cannot reach a later request), CKD_TIMEOUT goes to stderr and the command line
runs (via=process ckd_timeout=1). The watchdog's output is detached, otherwise the command substitution would wait for
its sleep (found by the test: 2 s per call before the fix). bench/sc1/p4a/p4a_fifo_test.sh runs the router with fake
daemons that take a request and die, that never read, or that are dead, and with the real daemons.

## 8. The slowest step (item 6)

Warm interval path, per request (scratch evidence timing/steps.tsv, kernel_profile.txt): shell start ~1 ms, t_cc lookup
~1-2 ms, pln_kernel4 parse 0.45 ms, exact evaluation 0.04 ms, budget search + print ~10 ms with the linear scan over k.
The search was the slowest step; it is now a binary search over k (about 6 interval passes instead of up to 16 or more),
3.2 ms on w2, with identical output. The next replacement would store each answer's accepted k in the pack at
verification time and evaluate once at that k (one pass). In the cold path the slowest step is the replay (~0.3 s:
exact-rational interval arithmetic with K = 32), then the C export (~0.4 s).

## 9. The budget chosen for w2

eps_s = 2^-13 (1.2e-4), eps_c = 2^-7 (7.8e-3). It is the tightest power-of-two pair in the sensitivity table where the
eps > 0 mode approximates at all: at (2^-16, 2^-10) every answer is exact; at (2^-13, 2^-7) three answers (q0, q4, q10)
are intervals with 6 pruned nodes, widths up to 1.0e-4 (s) and 4.6e-3 (c); looser budgets give the same three answers
with fewer pruned nodes and confidence widths up to 0.0126. For scale: the chainer moves q6's confidence by 6e-3 and its
strength by 0.25 between b1000 and b2000.

## 10. Limits

- The closure is exact for the exporter's DAG, which misses chainer proofs on q1, q2, q11, q13 (section 3).
- On w2 the approximation saves no time: the closure is about 33 nodes per query; the interval answers exist to
  exercise the eps > 0 certificate. Whether pruning pays is the scale test's question.
- Pruning is defined for L, M, C, V, W, X only; other ops are evaluated exactly (or block pruning below them).
- No a-priori composition for the confidence; its interval is the box.
- The served observation omits the program's non-query output.
