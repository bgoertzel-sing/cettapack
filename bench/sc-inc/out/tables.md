### Table 0. 1a cold ledger of the unedited files (ms; 1a v3.2 acceptance log, w4 from the v3.1 w4 gate log)

| workload | export (python, in sigcache) | proofs | gen | capture (chainer, whole file) | mk_replay | capture share |
|---|---|---|---|---|---|---|
| smokes | 694 | 62 | 29 | 12223 | 31 | 93.7% |
| deductionrevision | 91 | 17 | 20 | 2187 | 26 | 93.4% |
| toothbrush | 77 | 17 | 19 | 1122 | 19 | 89.4% |
| mfi | 80 | 19 | 40 | 855 | 16 | 84.6% |
| w3 | 317 | 17 | 313 | 54972 | 220 | 98.4% |
| w4 | 7273 | 89 | 3829 | 1832029 | 4059 | 99.2% |
| brag | 65 | 16 | 19 | 5743 | 20 | 98.0% |
| direct | 61 | 17 | 41 | 609 | 16 | 81.8% |
| existential_residual | 80 | 17 | 39 | 1180 | 17 | 88.6% |
| flyingraven | 65 | 36 | 19 | 6877 | 23 | 98.0% |
| raveninduction | 73 | 16 | 18 | 2484 | 18 | 95.2% |
| ravenind_impl | 787 | 17 | 100 | 778 | 17 | 45.8% |
| w2 | 916 | 19 | 21 | 0 | 0 | 0.0% |
| stationops | 420 | 57 | 44 | 450 | 16 | 45.6% |

### Table 1. Dependency map: what one edit changes (measured, byte-compared)

dag: changed query segments / segments, after relocation (depmap.py; full re-export per edit). cap: capture lines changed besides the edited form's own line, out of the lines before and after it (capdiff.py --noq).

| workload | edits | dag tv | dag fact_add | dag fact_rm | dag rule_add | dag rule_rm | dag query_add | dag byte-identical | cap lines changed (other than edited) | edited line changed (tv) |
|---|---|---|---|---|---|---|---|---|---|---|
| smokes | 21 | 0/1 0/1 0/1 1/1 0/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/2 1/2 | 4/21 | 0 of 198 (21 edits) | 5/5 |
| deductionrevision | 21 | 1/2 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 | 1/2 1/2 1/2 | 1/3 1/3 | 0/21 | 0 of 152 (21 edits) | 5/5 |
| toothbrush | 21 | 1/1 1/1 1/1 1/1 1/1 | 1/1 0/1 1/1 0/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/2 1/2 | 2/21 | 0 of 219 (21 edits) | 5/5 |
| mfi | 20 | 2/4 2/4 2/4 2/4 2/4 | 2/4 0/4 2/4 | 2/4 2/4 2/4 2/4 | 2/4 2/4 1/4 | 2/4 2/4 2/4 | 1/5 1/5 | 1/20 | 0 of 184 (20 edits) | 5/5 |
| w3 | 21 | 0/3 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 | 0/3 1/3 0/3 | 1/4 1/4 | 18/21 | 0 of 83085 (21 edits) | 5/5 |
| w4 | 21 | 0/20 0/20 0/20 2/20 0/20 | 0/20 0/20 0/20 0/20 | 0/20 0/20 0/20 0/20 | 0/20 0/20 0/20 | 0/20 0/20 0/20 | 1/21 1/21 | 18/21 | not run | not run |
| brag | 19 | 0/0 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 | 0/0 0/0 0/0 | - | 19/19 | not run | not run |
| direct | 19 | 3/3 3/3 3/3 3/3 3/3 | 0/3 2/3 2/3 1/3 | 3/3 3/3 3/3 3/3 | 3/3 1/3 3/3 | 1/3 1/3 3/3 | - | 1/19 | not run | not run |
| existential_residual | 19 | 2/5 4/5 3/5 2/5 4/5 | 0/5 0/5 0/5 0/5 | 4/5 4/5 4/5 4/5 | 1/5 1/5 1/5 | 3/5 2/5 2/5 | - | 4/19 | not run | not run |
| flyingraven | 21 | 3/3 3/3 3/3 3/3 1/3 | 3/3 3/3 3/3 3/3 | 3/3 3/3 3/3 3/3 | 3/3 3/3 3/3 | 3/3 3/3 3/3 | 1/4 1/4 | 0/21 | not run | not run |
| raveninduction | 15 | 1/1 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | - | - | 1/2 1/2 | 0/15 | not run | not run |
| ravenind_impl | 6 | - | - | - | 1/1 1/1 1/1 | 1/1 1/1 1/1 | - | 0/6 | not run | not run |
| w2 | 21 | 14/14 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 | 14/14 14/14 14/14 | 1/15 1/15 | 0/21 | not run | not run |
| stationops | 19 | 0/0 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 | 0/0 0/0 0/0 | - | 19/19 | not run | not run |

### Table 2. Cost per edit: full rebuild vs per-form memo

All times in ms; m = measured, e = estimated. Common to both: export (m, per edit, python export_kb3 = the 1a cold export), proofs + gen + mk_replay (e: 1a cold ledger of the unedited file). Full = the 1a cold capture (chainer run of the whole file; e: the ledger value; noq = its compile-only part, m: base). Partial = compile only the new or changed form alone (m, cappart.py; deletes and query adds need no chainer run).

| workload | export (m, median) | proofs+gen+mk_replay (e) | capture full (e) | capture compile-only (m, base) | partial cap (m, median / max) | full rebuild | partial | ratio | partial cap byte-equal to in-context |
|---|---|---|---|---|---|---|---|---|---|
| smokes | 58 | 122 | 12223 | 817 | 124 / 171 | 12403 | 304 | 40.8x | 12/12 |
| deductionrevision | 62 | 63 | 2187 | 565 | 116 / 197 | 2312 | 241 | 9.6x | 12/12 |
| toothbrush | 70 | 55 | 1122 | 410 | 225 / 324 | 1247 | 350 | 3.6x | 12/12 |
| mfi | 63 | 75 | 855 | 719 | 126 / 327 | 993 | 264 | 3.8x | 11/11 |
| w3 | 358 | 550 | 54972 | 46307 | 84 / 128 | 55880 | 992 | 56.3x | 12/12 |
| w4 | 6318 | 7977 | 1832029 | not run | 88 / 233 | 1846324 | 14383 | 128.4x | no per-edit ref; memochk 40/40 |
