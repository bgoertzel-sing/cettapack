# sc-fe v3: unsound-verdict fixtures, P2C/P2D fast path, background gate, C export

Task: t-2026-12-07-cettapack-sc-fe-v3. Branch hive/t-2026-12-07-cettapack-sc-fe-v3 (from fe-followups dc6e933).
Supersedes: t-2026-12-07-cettapack-sc-fe-followups

## Summary

TBD (filled in when the w4 gates finish)

## 1. Unsound verdicts -> named rules + fixtures (commit 72de796)

fe_check now refuses the 6 unsound cases named in the order, each with a named rule. Each case has a fixture in fe_adv.py (9 v3 fixtures).

| Case | Rule (verdict) | Why |
|---|---|---|
| existential_residual e1/e4 (TV edits inside an Or fold) | `tv_in_or_fold` | the chainer orders disjunction witnesses by TV, so changing a TV can reorder the answer |
| machine_failure_inversion e19/e20 (added query) | `query_add_connective:Or` | the added query uses Or, and the fast path cannot reproduce how the chainer handles it |
| raveninduction e19/e20 (added query) | `query_add_ctx_ids` | the added query's proofs carry ctx ids. If an earlier query is served native, the chainer's global ctx counter does not advance, so plain gives (2,3) and replay gives (0,1) |

Verdict table rerun with the 72de796 binary (out ve_v3b, 294 rows): covered goes from 93 to 81. Exactly 12 rows changed, and every one went from covered to not_covered:
- ER e0/e1/e3/e4 `tv_in_or_fold`. The rule also catches e0/e3, which is conservative. ER e2 stays covered.
- mfi e19/e20 `query_add_connective:Or`
- raven/smokes/toothbrush e19/e20 `query_add_ctx_ids`. smokes and toothbrush were SAME in v2 because their q1 was served native. The rule refuses them anyway because it cannot know in advance which earlier query will be served native.

## 2. Fast path and gate with P2C/P2D on (commit 59d56de)

The fast replay is built from cap lines only. Main's P2C/P2D lines (capq, capqc, capw, capw-end) come from a whole-file capture, which the fast path never runs. A query with no such lines falls back to the chainer (mk_replay FALLBACK). That is correct, only slower. New fe_carry.py decides whether the base P2C/P2D lines may be carried to the edited program. It carries all of them only if the edit:
- reaches no query: no changed form's head functor is in any R(q) from the base fesig Q lines (the same rule as fe_pq_check);
- adds or removes no query form;
- leaves the openq/closedq/writeq tables (qx, rq, kind, statement) equal to the base's.

Otherwise it carries none. I chose not to do per-query carry for edits that reach some queries. A routed query's writer effects (capw) change the state that later queries see. On the v2 table, no covered edit reaches only some queries (17 reach none, 76 reach all), so per-query carry would buy nothing here. The gate (fe_verify) filters the whole-file capture to the same carried set before its byte compare.

- Canary (p2canary): a corrupted carried capqc line gives agree=false and FE-GATE MISMATCH, and the program sha is revoked.
- Non-w4 covered edits with P2C on (out/v3/gate_p2_nonw4.jsonl): **67 of 67 agree** (9 carried, all s0_w3_benchgen; 58 not carried).

## 3. Background gate, forced DIFF (commit 6bc734a)

fe_route.py serves the fast replay at once and does not gate on the serving path. With `--carry`, a no-reach edit also gets the P2C/P2D lines. The router then starts fe_verify.py detached at nice 19, with one gate at a time via its flock. If that whole-file gate disagrees, it deletes the serve and replay files and adds the program sha to MEMO/revoked. After that, every route of that program prints `FE full revoked` and takes the full path.

Forced DIFF demo (fe_p2diff.sh, using the p2canary corrupted capqc line, on s0_w3_benchgen e0, a no-reach edit; out/v3/p2diff.log, p2diff_ledger.txt):
- first route: `FE fast`, route1_ms=2594, serve file present;
- background gate: gate_ms=99573, agree=false, `FE-GATE MISMATCH ... -> revoked, full path next`; afterwards serve_exists=0, replay_exists=0, revoked=1;
- second route of the same program: `FE full revoked`; ledger fe_mismatch_total=1.

No-reach gate time: the background gate on the 9 non-w4 carried (no-reach) edits takes median 88.6 s, max 99.4 s. The answer on the serving path for those edits takes median 0.39 s, max 2.9 s.

## 4. C export (commit 6bc734a)

fe_rebuild.py with FE_CEXPORT=<t_exp> uses the C exporter (as accept_p2d). FE_EXPORT_CMP=1 also runs export_kb3.py and byte-compares the two. fe_cexport_cmp.py: **308 of 308 byte-equal** (all edits plus base programs, dag and map). Total export time is 120.4 s in C against 1396.7 s in Python (out/v3/cexport_cmp.log).

On w4 with P2C and carry on (out/v3/w4_p2_*.jsonl, e0/e1):

| exporter | export_ms | rebuild_ms | answer_ms |
|---|---|---|---|
| Python | 58911 / 63217 | 73856 / 74575 | 2453 / 3730 |
| C | 2799 / 4651 | 18018 / 18413 | 4183 / 4976 |
| C + compare | (EQ both) | 78834 / 85651 | 4408 / 2542 |

## 5. Acceptance

| Check | Data | Result |
|---|---|---|
| Verdict table with named rules (72de796) | ve_v3b verdicts.tsv | 294 rows, 81 covered; the 6 unsound cases (and 6 more of the same kind) refused |
| Fixtures | fe_adv.py (9 v3 fixtures) | refused with the named rule |
| Non-w4 covered edits, gate vs fast path, P2C on | out/v3/gate_p2_nonw4.jsonl | 67 of 67 agree, 0 wrong |
| w4 covered edits, gate vs fast path, P2C on + C export | out/v3/w4_gate.jsonl | TBD |
| w4 first answer (rebuild + answer), before -> after | out/fast_w4_fu.jsonl -> out/v3/w4_gate.jsonl | before median 65.4 s, max 99.1 s; after TBD |
| No-reach gate time (background, nice 19) | out/v3/gate_p2_nonw4.jsonl | median 88.6 s, max 99.4 s (n=9) |
| Forced DIFF drops the entry and replay | out/v3/p2diff.log | dropped, revoked, next route full |
| C export byte-equal to Python | out/v3/cexport_cmp.log | 308 of 308 |
| Flags off (accept.sh RUNS=3, HEAD 6bc734a) | out/v3/acc_off.log, .summ | 13 of 13 files PASS in each of 3 runs (39/39 replay_vs_plain=PASS). capture_expanded is EQ everywhere except s0_w2_wmtm, which reports '-' because it is chainer-only, the same as the fe-followups baseline |
