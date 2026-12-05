# p2a suite coverage: own TV-exact checker (bench/sc-cov)

The reach's coverage.py (340 queries) has no copy here (block answer 1, 07:05). So the suite is measured with an
own checker, bench/sc-cov: every query form the S1 exporter treats as a test in PeTTaChainer b0e24f9b tests/ and
examples/ (files_q.txt, 57 files; ids in qlist.tsv, per file in qsum.txt: in-scope and nested counts). The chainer
reference is run_ref.sh (chainer STVs per query). The kernel side is run_kern.sh (export_kb3.py + pln_kernel3).
cov_cmp.py marks a query exact only when the kernel's (statement, s, c) multiset equals the chainer's bit for bit.

Universe: 216 in-scope queries in the 57 files, plus 13 nested ones in those files (51 over all 126 tests/+examples/ files) (inside let or functions) that are out of scope and never
exact. The 340 counts more forms, including the py tests' queries with their own drivers, so these numbers
are not on the same scale as 340/71.
forward_incremental_base_rates (4 ids) timed out in the main reference run (noref). Its reference is
ref_fibr (separate run, same tool), so those rows are in cmp_*_fibr.tsv.

| stage | exporter / kernel | exact of 216 | change |
|---|---|---|---|
| baseline | c830219 | 65 + 1 (fibr#84) = 66 | |
| step 0 (per-test KB snapshot) | + snap() | 67 + 1 = 68 | +2: explicit_exists#43, #44 |
| P9 (fold F + inversion U, fallbacks a/b/c/e) | 3e28d2e | 89 + 4 = 93 | +25 |
| P9 after review 1 ((b) order proof, (c) budget floor) | f63e265 | 72 + 4 = 76 | -17 vs P9: the 16 py_acceptance s10_t2/s10_t3/s25_t3 ProbePaysOff folds and base_rate_cache#9 are order-dependent and now fall back (kempty), 0 regressions vs step 0 |

Regressions: 0 at each stage (no exact query loses exact). P9 adds no new diff. Its one diff in development,
or_inversion_conditioned_merge#11, is refused by fallback (e).

P9 +25 against the design's +26 (p2-coverage-design.md section 4):
- The same 22: py_acceptance s10_t2#80-85, s10_t3#80-85, s25_t3#170-175 (18), implication_inversion#4, and
  base_rate_cache#4, #6, #9 (with the snapshot). Plus forward_incremental_base_rates #11, #55 and #76 (3).
- base_rate_cache#30 (brKb2) has a store-computed-base-rate (0.2, 1e-4) on (P $x). P9 condition (a) refuses
  any stored computed rate, so #30 falls back. The design counted it as unlocked through P16. Following (a)
  costs -1 (explained).
- base_rate_cache#36 (brKb3, stored (0.5, 0.9)) is refused by (a), as required.

Pre-existing diffs (21 after step 0, unchanged by P9; 26 at baseline, of which base_rate_cache#4/6/9 became
P9 targets and explicit_exists#43/44 became exact): best_first_runtime x9, flyingraven#7-9,
experimental_flyingraven_member#8, lifting_merge x5, negated_evidence_merge#6, or_inversion_conditioned_merge#12,
query_adds#13. These are kernel-vs-chainer differences that predate p2a. A routed file is protected from them
by the per-file byte gate (f). or_inversion_conditioned_merge#12 has the same cause as #11: the exporter drops
the BiImplication compileadd. A general refuse-on-dropped-compileadd rule is a candidate for a later phase.

## Review 1 (2026-12-05)
- qlist.tsv / qsum.txt were from an earlier listing over all 126 files with the old stem names (ids like test_x#k, 1 of 215 matching
  the 216 cmp ids). Regenerated with cov_list.py over files_q.txt: 216 ids, identical to the cmp_*.tsv id set.
- cmp_p9_review1.tsv / cmp_p9_review1_fibr.tsv: exporter f63e265. The 17 lost rows are kempty with REFUSED 'p9-b fact order':
  the fold's float sums differ between orders of its terms (e.g. s10_t2: 11 terms over 3 distinct (s, c)), so the exporter can no
  longer claim the chainer's order is irrelevant. They were exact before only because the chainer's actual order happened to equal
  the exporter's KB order, which the exporter did not prove.
