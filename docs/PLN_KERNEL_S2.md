# PLN kernel S2 (M6 build, vm2): Not / accepted?, search-dependent base rates, in-process CeTTa wiring, w1-w4 equivalence

Task t-2026-12-02-cettapack-pln-kernel-s2-m6-v2 (carries over v1 t-2026-12-01-...-s2-m6, cancelled).
Branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2, cut from 27ae36c (S1 HEAD; main 0e83e7f does not contain S1). CeTTa base a9b3a811. Never pushed.

## Summary
(TO FILL when steps 1, 3, 4 and timings land: one or two plain paragraphs: coverage of w1 (11), w2 verdict, in-process routing, speedup, go/no-go.)

## 1. Step 1: Not, accepted? forms, Compute atoms (owner: v2.claim thread)
(TO FILL: exporter + kernel ops, w1 all 11 examples compared, diffs explained.)

## 2. Step 2 (c): search-dependent base rates
Source: bench/s2/trace/STEP2_SUMMARY.md (details MECHANISM.md, SAM_flyingraven.md, BRAG_trace.md, W2_trace.md).
- brag (6 accepted? queries): NOT search-dependent. A static fold in KB order (direct fact first, then rule children in insertion order) is bit-exact. Matching costs only a kernel change.
- w2 Q1, Q4: search-dependent (budget). The c_soil / c_promoted folds are committed once at the unrefined prior and never refined within budget 100.
- flyingraven Sam: search-dependent (arrival order). The merge takes an early Not snapshot.
- Both values per query are in STEP2_SUMMARY.md, and the replays reproduce the chainer bit-exactly from the consumed inputs.
- Cost of matching w2 Q1/Q4 and Sam: re-implementing the chainer's agenda (priorities, budget, harvest seeding), i.e. reproducing the search. No tolerance is picked. The design question goes to andy and Ben through cos.

## 3. Step 3 (d): in-process wiring (patch 0013)
Source: upstream/cetta-s2/README.md + 0013 patch.
- Apply order on a9b3a811: upstream/cetta 0001-0004, cetta-s0 0005, cetta-np 0009 and 0010, cetta-s2 0013.
- 0013 adds src/cettapack_pln.{c,h}, src/cettapack_tvf3.h, a Makefile entry and the petta_libpl.c foreign predicates cettapack_pln_load/lookup/answers. A query whose (kb, goal) is in scope and not on the deny list is answered by the kernel in the same process; anything else falls through to the chainer.
Routing, first kernel run of the paired timing (source bench/s2/eq/t3/ROUTING.txt = bench/s2/timing/routing.txt):
- The kernel answers 28 queries itself: w1 13, w2 12 and w3 3. Another 13 fall back to the chainer: w1 11 and w2 2. Other routes: 0.
- The w1 queries that fall back are existential_residual (5 Exists forms), flyingraven (3, 2 of them on the deny list) and stationops_fold_inverse (3, WeightedSubsetDP compute). w2 has 2 queries on the deny list. base_rate_acceptance_game has no query, so it has no route lines.
- The w1 native route lines number 13 but the compare counts 15 answers, because one route line can carry more than one answer.
- Fallback check (bench/s2/eq/w1t3/fbcheck.log): each w1 chainer-routed answer was compared with a plain run of the unwrapped example on the same cetta. 8 of 11 appear word for word. The other 3 are in stationops, whose plain run prints only test verdicts (3/3 pass). Their values are inside the asserted ranges (stationops_assert_check.txt): pump 0.7772727 in (0.7772, 0.7773), motor 0.2227273 in (0.2227, 0.2228), and mass cell 0.022 in (0.0219, 0.0221). Result: fallback 11/11 OK.
- The wrapper keeps every compileadd so that the fallback still works. As a result the kernel arm also pays the cetta KB ingest (see 4.5).

## 4. Step 4: equivalence and timing
### 4.1 w1 (all 11)
Source: bench/s2/eq/w1t3 (commit ab6dd08).
- The wrappers (s2t3_<n>) were regenerated from dags built by the committed exporter 21f29e1. All 11 run with rc=0.
- Native answers: 15/15 TV-EQ against the expected proofs and values from exp_proofs/cmp_native, with 0 TV-DIFF and 0 NOEXP.
- Fallback answers: 11/11 OK (see section 3).
- Diffs explained: the earlier s2w1 wrappers loaded tmp/k3 proofs made before R1Q. When the proofs are rebuilt from the R1Q dags, 7 of 11 are identical and 4 differ: deductionrevision (same proof, different order), existential_residual (2 fewer proofs), flyingraven (3 down to 2) and machine_failure_inversion (a different first proof, an Or form). All 4 still give TV-EQ answers, or route to the fallback, under the R1Q dags.
### 4.2 w2: the chainer answer depends on the search budget
Source: bench/s2/eq/W2_BUDGET.md (every value, full precision).
- Stable from b500 through b2000: Q0 and Q4 only.
- Q1, Q6 and Q10 are equal at b500 and b1000 but move at b2000. Q6 goes from .99997/.0181 to .7547/.0242 once it reaches 110 inversions and the note*_impl paths. Q10 goes from .64951/.05893 to empty.
- Q6 at b4000: killed after 1278 s. At b8000: timeout at 3000 s. Neither gave an answer, so no stabilising budget was found.
- Q2, Q3, Q8, Q11, Q12 and Q13 already move between b500 and b1000.
- Cost on vm2: all 14 queries at b500 190.9 s, at b1000 585.5 s, at b2000 more than 900 s (timeout). A single query at b2000 takes 133-497 s.
- Native kernel3 computes the full closure, so it equals the chainer only where the chainer has reached that closure. Exporter fix R1Q (rule ids in evidence sets, memo reset per query) is bit-exact against b1000 on Q4, Q5, Q7, Q9 and Q10. Q0 residual: an extra native path (the inh_clear / note8 inversion chain) wins the max-conf, while child 28 alone is bit-exact. Q6 residual: search-dependent c_soil base rate. Routing: search_dep_s2 deny list goes to the chainer.
- Discarded: the prune heuristics fitted to unconverged answers, and the blanket "hyp leaves get evidence" fix (it breaks 4 w1 examples).
### 4.3 w3 (TO FILL) ; 286 base-rate folds: closed in bench/s2/trace/W3_FOLDS.md (286 fold-fires, 261 consumed, consumer table by formula/slot)
### 4.4 w4
Source: bench/s2/eq/w4 (commits 254a580, 21f29e1).
- Before: export_kb3's generic join timed out on w4 (39920 compileadds, 300 s). Cause: ground() matched every pattern against the whole pool (about 25000 Implications against about 40k atoms).
- Fix: export_kb3.py is now exactly R1Q plus an order-preserving (arity, head) candidate index. Its dag and map are byte-identical to R1Q on all 11 w1 examples, w2 and w3 (bench/s2/eq/regen_254a580.log, 13/13 SAME, rc=0). The w3 export drops from 8.7 s to 1.0 s.
- w4: export rc=0 in 93.6 s; pln_kernel3 rc=0 in 68 ms (fires A=1600, M=800).
- Answers: 20/20 (f, c) are string-exact against the S1 kernel2 answers (w4cmp.txt). In S1, kernel2 was 20/20 bit-exact against the chainer over 3 runs (evidence/s1-2026-12-01/w4k_r3). The w4 metta sha 45a0711a is the same as in S1.
### 4.5 Paired timings vm2 RUNS=3, build included (owner: t3v2.claim) (TO FILL)

## 5. Go/no-go for stage 3 (TO FILL)
