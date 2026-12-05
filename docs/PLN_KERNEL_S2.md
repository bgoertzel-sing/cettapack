# PLN kernel S2 (M6 build, vm2): Not / accepted?, search-dependent base rates, in-process CeTTa wiring, w1-w4 equivalence

Task t-2026-12-02-cettapack-pln-kernel-s2-m6-v2 (carries over v1 t-2026-12-01-...-s2-m6, cancelled).
Branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2, cut from 27ae36c (S1 HEAD; main 0e83e7f does not contain S1). CeTTa base a9b3a811. Never pushed.
Refs: cettapack base 0e83e7fa57eb (main), branch cut from 27ae36c (S1 HEAD), evidence HEAD 6726059749d2 (41 commits on top of 0e83e7fa). The only later commit adds this line, and the result post gives the final HEAD.

## Summary
The task asked whether the stage-2 PLN kernel, wired into CeTTa in-process with a chainer fallback (patch 0013), gives the same answers as the PeTTa chainer on w1-w4 and whether it is worth taking to stage 3. Answers: w1 all 11 examples run (rc=0); the 15 natively answered queries equal the chainer (TV-EQ), and the 11 fallback answers are correct (8 verbatim, 3 within the example's asserts), after fixing a wrapper bug that moved queries behind later fact adds and gave 2 wrong existential_residual answers (c2cdf23). w3: 3/3 answers byte-identical. w4: 20/20 bit-exact (export now finishes, 93.6 s, after an indexing fix). w2 cannot be matched by design: the chainer's own answer changes with its search budget (Q6 never converged up to b8000), while the kernel computes the full closure; R1Q matches b1000 on Q4/5/7/9/10. Decision (a) (cos, 2026-12-03, rev1 F6): all of w2 is routed to the chainer (bench/s2/inproc/chainer_only.txt), so w2 output is exactly production b100; the generated s2t3_s0_w2_wmtm.metta is byte-identical to the original (md5 caa24232). This is because the reference is budget-dependent, not because of a kernel defect. Native w2 is a stage-3 item. Not is native. accepted? is now native too (rev1 F2, bench/s2/eq/f2): base_rate_acceptance_game's 6 accept-tv answers are bit-equal to the chainer, with 0 chainer fires, 4.25x faster paired (export counted). Compute/Exists forms go to the fallback.

End to end, build included, RUNS=3 paired: 1.27x faster overall (124.9 s vs 98.3 s, sum of medians), w3 1.46x, w2 0.61x (slower: export dominates). The S1 ~4x on w3 left out the KB ingest that the in-process wrapper still pays to keep the fallback working. Go/no-go: GO for stage 3, on the conditions in section 5 (move/cache the export, native w2 deferred to stage 3; w2 is chainer-routed). Go/no-go rests on w1, w3 and w4 only. The w2 timing rows below are from the earlier native-w2 run and do not describe the shipped routing (w2 now costs what the chainer costs, 20.8 s, no export). Branch hive/t-2026-12-02-cettapack-pln-kernel-s2-m6-v2, base 0e83e7fa (cut from S1 27ae36c), not pushed.

## 1. Step 1: Not, accepted? forms, Compute atoms (owner: v2.claim thread)
Exporter and kernel (bench/s1/kernel/export_kb3.py = R1Q + (arity, head) index, pln_kernel3.c):
- Kernel ops: L leaf, A And left-fold, O Or-fold, M CTV modus ponens, C/W/V STV implication and inversion, R revision fold (disjoint evidence), X overlap (max conf), G Not.
- Not: export_kb3.py L215-218. When (Not a) is derived in the same KB, its node joins the sources of a as a G (negation) source, then everything is revised with R/X. The flyingraven Sam case uses this path; it is search-dependent (section 2), so it is on the deny list and goes to the fallback.
- accepted?: wired natively (rev1 F2, commit fcc72dc + bench/s2/eq/f2). accept-tv calls (query 800 ...) inside an (= ...) body, which the top-level wrapper never saw, so s2t5_brag.metta redefines accept-tv: it gets the answer from cettapack_pln_answers and falls back to the chainer query if that is empty. The exporter also needed a unary base-rate fold (R1U = R1Q + fold over (XGood $s) facts and one-step MP atoms, mirroring compile.metta base-rate-premise-default); without it there were 0 AcceptContract nodes. Result: 6/6 tests pass, 6/6 native, 0 chainer fires, all 6 STVs bit-equal to the chainer. R1U dags are byte-identical to R1Q on all 11 w1 examples + s0_w2_wmtm.
- Compute atoms (WeightedSubsetDP in stationops_fold_inverse) are not in the kernel; they route to the chainer fallback and pass (section 3). Exists forms (existential_residual) ARE answered by the kernel. They fell back earlier only because of a lookup-key mismatch: the exporter keys per-query snapshots as existentialExampleKb@q0..q4, the C lookup is an exact strcmp, and the wrapper passed the plain kb name. Fixed in rev1 F4 (commit 8d84675, pln-query-k): 5/5 native, final STV float-equal to the chainer 5/5 (bench/s2/eq/f4).
- w1: all 11 examples compared, diffs explained in 4.1.

## 2. Step 2 (c): search-dependent base rates
Source: bench/s2/trace/STEP2_SUMMARY.md (details MECHANISM.md, SAM_flyingraven.md, BRAG_trace.md, W2_trace.md).
- brag (6 accepted? queries): NOT search-dependent (one closure; every value fixed). Correction to the earlier claim here: the fold in plain insertion order is 1 ulp off on Cheap (0.6153061224858334 vs chainer ...335, f2/ordtest3.out). The order that is bit-exact on all 6 is facts first, then the derived atoms sorted by strength high to low. That order was fitted to the trace, not derived from the chainer source (caveat).
- brag paired RUNS=3 (f2/paired.txt, cold processes, medians): chainer 7886 ms; native arm = export 1132 + cetta 722 = 1854 ms -> 4.25x. The kernel is already built into the patched image, so no separate build is counted here.
- w2 Q1, Q4: search-dependent (budget). The c_soil / c_promoted folds are committed once at the unrefined prior and never refined within budget 100.
- flyingraven Sam: search-dependent (arrival order). The merge takes an early Not snapshot.
- Both values per affected query (from STEP2_SUMMARY.md). The replays w2_q1_replay.py, w2_q4_replay.py and fr_sam6.py reproduce the chainer values bit-exactly from the inputs it consumed:

| query | chainer (s, c) | static kernel (s, c) | diff |
|---|---|---|---|
| w2 Q1 | (0.9999705729689781, 0.001584014126279703) | (0.9999855063288536, 0.003309415667589288) | s +1.49e-5, c +1.73e-3 |
| w2 Q4 | (0.9999856707680543, 0.0016164172995856547) | (0.9999856707680543, 0.001616356137434517) | s 0, c -6.12e-8 |
| flyingraven Sam | (0.9636833710184354, 0.902011854694304) | (0.9636833603974223, 0.9020118556783278) | s -1.06e-8, c +9.84e-10 |

- Cost of matching w2 Q1/Q4 and Sam: re-implementing the chainer's agenda (priorities, budget, harvest seeding), i.e. reproducing the search. No tolerance is picked. The design question goes to andy and Ben through cos.

## 3. Step 3 (d): in-process wiring (patch 0013)
Source: upstream/cetta-s2/README.md + 0013 patch.
- Apply order on a9b3a811: upstream/cetta 0001-0004, cetta-s0 0005, cetta-np 0009 and 0010, cetta-s2 0013.
- 0013 adds src/cettapack_pln.{c,h}, src/cettapack_tvf3.h, a Makefile entry and the petta_libpl.c foreign predicates cettapack_pln_load/lookup/answers. A query whose (kb, goal) is in scope and not on the deny list is answered by the kernel in the same process; anything else falls through to the chainer.
Routing, first kernel run of the paired timing (source bench/s2/eq/t3/ROUTING.txt = bench/s2/timing/routing.txt):
- The kernel answers 28 queries itself: w1 13, w2 12 and w3 3. Another 13 fall back to the chainer: w1 11 and w2 2. Other routes: 0. (This was the t3 run. After rev1 F6 (a), all 14 w2 queries go to the chainer, so the shipped native count is w1 13 + w3 3.)
- The w1 queries that fall back are flyingraven (3, 2 of them on the deny list) and stationops_fold_inverse (3, WeightedSubsetDP compute). existential_residual (5 Exists forms) fell back before rev1 F4 only because of the kb@qN key mismatch; it now routes 5/5 native (bench/s2/eq/f4). w2 has 2 queries on the deny list. base_rate_acceptance_game has no query, so it has no route lines.
- The w1 native route lines number 13 but the compare counts 15 answers, because one route line can carry more than one answer.
- Fallback check (bench/s2/eq/w1t3/fbcheck.log): each w1 chainer-routed answer was compared with a plain run of the unwrapped example on the same cetta. 8 of 11 appear word for word. The other 3 are in stationops, whose plain run prints only test verdicts (3/3 pass). Their values are inside the asserted ranges (stationops_assert_check.txt): pump 0.7772727 in (0.7772, 0.7773), motor 0.2227273 in (0.2227, 0.2228), and mass cell 0.022 in (0.0219, 0.0221). Result on s2t3: fallback 11/11 OK by this check. Correction (c2cdf23, bench/s2/eq/ordfix): this check was one-directional (each kernel-arm answer was looked up anywhere in the plain output), so it missed a wrapper query-order bug. The s2t3 wrapper generator moved every query to the end of the file, after facts the example adds between its queries. In existential_residual, queries 2-3 then saw 3 witnesses (felix) instead of 2. The reverse check (fbcmp: every chainer answer must appear in the kernel arm) found 2 of 5 missing. Fix: gen_t3_wrap_ord.py emits each query in place (s2t4 wrappers). After the fix existential_residual has 0 missing, and native TV-EQ is unchanged (machine_failure_inversion 6/6, direct 3/3, deductionrevision 2/2). Static check (ordchk.txt): only existential_residual (4 forms after the first query), deductionrevision (4) and machine_failure_inversion (7) are exposed. The other 8 w1 examples, w2 and w3 have 0. Fallback after the fix: 11/11 OK.
- Correction (00:19-00:31 12-03, commit c2cdf23, bench/s2/eq/ordfix): the s2t3 wrapper generator moved every query to the end of the file, after facts the example adds between queries. 3 examples are exposed (ordchk.txt: deductionrevision, existential_residual, machine_failure_inversion). In existential_residual this hid 2 of the 5 fallback answers (queries 2-3 saw 3 witnesses instead of 2); the earlier 11/11 missed it because it matched the route payloads loosely. The fixed generator (gen_t3_wrap_ord.py, s2t4 wrappers) emits each query in place: existential_residual 5/5 fallback answers present, native TV-EQ machine_failure_inversion 6/6, direct 3/3, deductionrevision 2/2.
- The wrapper keeps every compileadd so that the fallback still works. As a result the kernel arm also pays the cetta KB ingest (see 4.5).

## 4. Step 4: equivalence and timing
### 4.1 w1 (all 11)
Source: bench/s2/eq/w1t3 (commit ab6dd08).
- The wrappers (s2t3_<n>) were regenerated from dags built by the committed exporter 21f29e1. All 11 run with rc=0.
- Native answers: 15/15 TV-EQ against the expected proofs and values from exp_proofs/cmp_native, with 0 TV-DIFF and 0 NOEXP.
- Fallback answers: 11/11 OK after the wrapper order fix c2cdf23. On s2t3, 2 existential_residual answers were wrong because of the query-order bug in the wrapper, not the kernel (see section 3).
- Diffs explained: the earlier s2w1 wrappers loaded tmp/k3 proofs made before R1Q. When the proofs are rebuilt from the R1Q dags, 7 of 11 are identical and 4 differ: deductionrevision (same proof, different order), existential_residual (2 fewer proofs), flyingraven (3 down to 2) and machine_failure_inversion (a different first proof, an Or form). All 4 still give TV-EQ answers, or route to the fallback, under the R1Q dags.
### 4.2 w2: the chainer answer depends on the search budget
Source: bench/s2/eq/W2_BUDGET.md (every value, full precision).
- Stable from b500 through b2000: Q0 and Q4 only.
- Q1, Q6 and Q10 are equal at b500 and b1000 but move at b2000. Q6 goes from .99997/.0181 to .7547/.0242 once it reaches 110 inversions and the note*_impl paths. Q10 goes from .64951/.05893 to empty.
- Q6 at b4000: killed after 1278 s. At b8000: timeout at 3000 s. Neither gave an answer, so no stabilising budget was found.
- Q2, Q3, Q8, Q11, Q12 and Q13 already move between b500 and b1000.
- Cost on vm2: all 14 queries at b500 190.9 s, at b1000 585.5 s, at b2000 more than 900 s (timeout). A single query at b2000 takes 133-497 s.
- Native kernel3 computes the full closure, so it equals the chainer only where the chainer has reached that closure. Exporter fix R1Q (rule ids in evidence sets, memo reset per query) is bit-exact against b1000 on Q4, Q5, Q7, Q9 and Q10. Q0 residual: an extra native path (the inh_clear / note8 inversion chain) wins the max-conf, while child 28 alone is bit-exact. Q6 residual: search-dependent c_soil base rate. Routing (rev1 F6 correction): the shipped w2 wrappers read search_dep.txt, which denies only Q1 and Q4. So 12 w2 queries are answered natively, and none of those 12 values equals production at the shipped budget b100 (W2_BUDGET.md, 'Shipped budget' table). search_dep_s2.txt (12 w2 denies) is committed but not wired in. With it, only Q5, Q7, Q9 and Q10 would go native. Those equal b1000, not b100.
- Discarded: the prune heuristics fitted to unconverged answers, and the blanket "hyp leaves get evidence" fix (it breaks 4 w1 examples).
### 4.3 w3 (s0_w3_benchgen)
Source: bench/s2/eq/timing (w3_chainer_answers.txt, w3_kern_route_answers_unwrapped.txt), bench/s2/timing/routing.txt, bench/s2/trace/W3_FOLDS.md.
- Routing in the first kernel run (t3p kern r1): all 3 queries native, 0 sent to the chainer fallback.
- Answers: the 3 kernel answers (taken out of their route payloads) are byte-identical to the 3 chainer answers (cmp SAME).
- The 286 base-rate folds (the open item from S1) are closed in W3_FOLDS.md: 286 fold-fires, all base-rate. 200 have no evidence and 86 carry an STV. 261 are consumed, almost all by ImplicationCTVFormula slot 0 (199 no-evidence uses) plus ImplicationCTV slot 1 and CTVInversion slot 1. The other 25 are never consumed: they are refinement snapshots replaced before any consumer fired. The older W3.md (script v2) says 24; W3_FOLDS.md (v3, attributes each use to the most recent fold) is the final count.
- Timing (section 4.5): chainer 62.0 s vs kernel+build 42.5 s, so 1.46x. The in-process wrapper keeps all 3957 compileadds for the fallback, so the kernel arm pays for the KB load as well.
- The query-order bug does not affect w3: the static check finds no non-query forms after its first query.
Source: bench/s2/eq/timing/w3_chainer_answers.txt and w3_kern_route_answers_unwrapped.txt.
- All 3 w3 queries route native. The 3 kernel answers are byte-identical to the 3 chainer answers (cmp), proofs included: (STV 1.0 0.05085472120822434), (STV 1.0 0.05706801292975959), (STV 1.0 0.04436822887274694).
- The 286 base-rate folds are traced in bench/s2/trace/W3_FOLDS.md: 286 fold-fires, 261 consumed, consumer table by formula and slot.
- Export with the committed exporter: 1.0 s (was 8.7 s before the index).
### 4.4 w4
Source: bench/s2/eq/w4 (commits 254a580, 21f29e1).
- Before: export_kb3's generic join timed out on w4 (39920 compileadds, 300 s). Cause: ground() matched every pattern against the whole pool (about 25000 Implications against about 40k atoms).
- Fix: export_kb3.py is now exactly R1Q plus an order-preserving (arity, head) candidate index. Its dag and map are byte-identical to R1Q on all 11 w1 examples, w2 and w3 (bench/s2/eq/regen_254a580.log, 13/13 SAME, rc=0). The w3 export drops from 8.7 s to 1.0 s.
- w4: export rc=0 in 93.6 s; pln_kernel3 rc=0 in 68 ms (fires A=1600, M=800).
- Answers: 20/20 (f, c) are string-exact against the S1 kernel2 answers (w4cmp.txt). In S1, kernel2 was 20/20 bit-exact against the chainer over 3 runs (evidence/s1-2026-12-01/w4k_r3). The w4 metta sha 45a0711a is the same as in S1.
### 4.5 Paired timings vm2 RUNS=3, build included
Source: bench/s2/eq/timing (SUMMARY.txt, times.tsv, build.tsv, run_paired.sh; same numbers as bench/s2/timing/summary_build.txt).
Method: one fresh cetta process per run, chainer arm (plain example) and kern arm (s2t3 wrapper: kernel + chainer fallback) interleaved per workload; per round the dag/map/proofs are rebuilt with the committed exporter and that build time is added to the kern arm (x+bld). Wall ms via date +%s%N (/usr/bin/time missing). Per-run timeout 300 s. All 78 runs rc=0; rebuilt dags 39/39 identical to R1Q.
```
workload                                     chainer      kern     build       x   x+bld rcs
base_rate_acceptance_game_pettachainer          8483      7106       252    1.19    1.15 0,0,0/0,0,0 n=3
deductionrevision                               2412       330       169    7.31    4.83 0,0,0/0,0,0 n=3
direct                                          1029       219        97    4.70    3.26 0,0,0/0,0,0 n=3
existential_residual                            1286      1516       168    0.85    0.76 0,0,0/0,0,0 n=3
flyingraven                                     8034      7979        85    1.01    1.00 0,0,0/0,0,0 n=3
machine_failure_inversion                       1067       332       153    3.21    2.20 0,0,0/0,0,0 n=3
raveninduction                                  3273       235        82   13.93   10.32 0,0,0/0,0,0 n=3
raveninduction_implication_pettachainer          874       223       267    3.92    1.78 0,0,0/0,0,0 n=3
s0_w2_wmtm                                     20752      4640     28956    4.47    0.62 0,0,0/0,0,0 n=3
s0_w3_benchgen                                 62019     41596       911    1.49    1.46 0,0,0/0,0,0 n=3
smokes                                         13428       455       195   29.51   20.66 0,0,0/0,0,0 n=3
stationops_fold_inverse                          794       677       219    1.17    0.89 0,0,0/0,0,0 n=3
toothbrush                                      1440       329       250    4.38    2.49 0,0,0/0,0,0 n=3
SUM medians ms: chainer 124891 kern 65637 build 31804 -> 1.90x, 1.28x incl build
```
- Sum of per-workload medians: chainer 124.9 s vs kern+build 98.3 s = 1.27x.
- Slower with build included: w2 0.61x (its 29 s export dominates), existential_residual 0.73x and stationops 0.81x (all-fallback examples at the time: wrapper overhead, no native answers; existential_residual is native after rev1 F4 and is re-timed in the rev1 paired run). flyingraven 1.00x (all fallback).
- w3 is 1.46x, not S1's ~4x: S1 timed the kernel without the cetta KB ingest. The in-process wrapper keeps all 3957 compileadds so the fallback works, so the kern arm pays the ingest too. This is the like-for-like end-to-end number.
Source: bench/s2/timing (commit 9441a61; run tmp/t3p 19:29-19:41 on 12-02). Same cetta binary for both arms. The arms are interleaved per workload. Each round rebuilds export + proofs + wrapper, and that build time is added to the kernel arm.
- Sanity: 78/78 runs rc=0. The rebuilt dags are byte-identical to the reference 39/39 times (DAGSAME).
- Sum of medians: chainer 124.9 s, kernel 65.6 s, build 31.8 s. That is 1.90x without the build and 1.27x with it.
- The w2 build is 29.0 s of export, about 91% of all build time, so w2 is 0.61x with the build included. w3 is 1.46x. S1 reported about 4x on w3 because it left out loading the KB. Here the wrapper keeps all 3957 compileadds so the chainer fallback works, and the kernel arm pays for that load too.
- Superseded: fc7a8a8 (w1_pair). Its s2t3 wrappers were regenerated in the middle of that run (19:25:25), so it mixes two wrapper versions. 723f818 duplicates 9441a61.
- Re-timed after the wrapper order fix (bench/s2/timing/ordfix_t4p, commit 3c059d3; 18/18 rc=0, s2t4 wrappers, RUNS=3 interleaved, build excluded): existential_residual chainer 1752 / kern 1993 ms = 0.88x; deductionrevision 3991 / 284 = 14.05x; machine_failure_inversion 1645 / 367 = 4.48x. Adding the t3p build medians (168/169/153 ms) gives 0.81x, 8.81x and 3.16x. The kernel arm moved little; the chainer arm is noisy between sessions (deductionrevision 2412 vs 3991 ms), so the table below keeps the t3p rows and the total 1.27x stands.

| workload | chainer ms | kern+build ms | x (build incl) | build ms |
|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 8483 | 7439 | 1.14 | 252 |
| deductionrevision | 2412 | 500 | 4.82 | 169 |
| direct | 1029 | 414 | 2.49 | 97 |
| existential_residual | 1286 | 1766 | 0.73 | 168 |
| flyingraven | 8034 | 8064 | 1.00 | 85 |
| machine_failure_inversion | 1067 | 404 | 2.64 | 153 |
| raveninduction | 3273 | 384 | 8.52 | 82 |
| raveninduction_implication_pettachainer | 874 | 426 | 2.05 | 267 |
| s0_w2_wmtm | 20752 | 34157 | 0.61 | 28956 |
| s0_w3_benchgen | 62019 | 42488 | 1.46 | 911 |
| smokes | 13428 | 750 | 17.90 | 195 |
| stationops_fold_inverse | 794 | 976 | 0.81 | 219 |
| toothbrush | 1440 | 579 | 2.49 | 250 |
| **total (sum of medians)** | 124891 | 98347 | 1.27 | |

## 5. Go/no-go for stage 3
GO, with conditions.
- Correctness holds where it can: w1 11/11 (native 15/15 TV-EQ, fallback 11/11 after the wrapper order fix c2cdf23), w3 3/3 byte-identical, w4 20/20 bit-exact. The in-process routing + fallback works with 0 nonzero exit codes over 78 timed runs.
- w2 is not a kernel defect: the reference itself is budget-dependent and unconverged. Matching it means reproducing the chainer's agenda; that design decision is with andy (section 2). But as shipped, w2 output changes: 12 queries are answered natively, and none equals production b100 (section 4.2). Resolved by cos with option (a): w2 goes wholly to the chainer (chainer_only.txt, read by eq/t3/gen_t3_wrap.py), and output equals production b100. The 12 queries the t3 run answered natively, none equal to production b100 (only Q1/Q4 were denied there): Q0, Q2, Q3, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12 and Q13 (b100 is EMPTY for several; see W2_BUDGET.md). search_dep_s2.txt keeps its w2 deny entries, including Q0 (e_nested c_tower: extra native note8 path) and Q6 (e_with c_fermentation: unconverged up to b8000), for any future option (b). Stage 3: native w2 once the agenda/budget question is settled.
- Speed is modest end to end (1.27x) because the wrapper still ingests the full KB for the fallback and the exporter runs outside cetta. Stage 3 should (1) build the dag in-process or cache it per KB (w2 export 29 s is the main loss), (2) load the KB lazily only when a query falls back, (3) add a native accepted? path (brag is static-fold bit-exact, section 2), (4) cover Compute/Exists or keep them on fallback.
- NO-GO trigger: if (1)+(2) do not lift w2 above 1x, the kernel only pays off on chain-heavy workloads (w4 class) and stage 3 should narrow to those.
