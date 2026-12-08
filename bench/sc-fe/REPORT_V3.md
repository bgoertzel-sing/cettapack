# sc-fe v3: unsound-verdict fixtures, P2C/P2D fast path, background gate, C export

Task: t-2026-12-07-cettapack-sc-fe-v3b (continues cancelled v3). Branch hive/t-2026-12-07-cettapack-sc-fe-v3b (from fe-followups dc6e933).
Supersedes: t-2026-12-07-cettapack-sc-fe-followups

## Summary

Asked: is every covered verdict sound for the kernel route with P2C/P2D on, and is a covered w4 edit's first answer well under a minute? Yes to both, on this data. The 6 unsound P2F verdicts (and 6 more of the same kind) are now refused by three named rules. Every covered edit's fast answer matches the plain chainer with P2C/P2D on: all 14 covered w4 edits (6 reach + 8 carried) and 67 of 67 elsewhere, 0 wrong. The 9 carried w3 edits were also rechecked for matching answer lines (9 of 9). One caveat: 45 of the 67 non-w4 rows compare outputs where both sides exit rc=1 (section 2b). On the same 14 w4 edits, the first answer went from a median of 65.4 s (max 99.1 s) to 20.8 s (max 29.6 s), mostly because the KB export now uses the in-process C exporter, byte-equal on 308 of 308. No-reach edits are answered at once (median 0.39 s) while the gate runs in the background. A forced DIFF drops the memo entry and the replay. With flags off, everything is unchanged: 39 of 39 PASS over RUNS=3.

One point for cos to decide: for edits that reach queries (6 of the 14 covered w4 edits), the fast path builds its replay with P2C=0, because the P2C/P2D lines can't be carried there and recomputing them costs a whole-file capture (about 23 min). The serving default and the reference chainer stay P2C/P2D on, and the answers are checked against them. See section 2b. Commits are local on hive/t-2026-12-07-cettapack-sc-fe-v3b in work/v3-wt, not pushed (no write key).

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

### 2b. Reach edits with no carry: replay built with P2C=0 (v3b, commits 752ad70, 7146145)

w4 has 14 covered edits. 6 of them (e3, e16-e20) reach all queries, so they carry none of the P2C/P2D lines; the other 8 (e0-e2, e4, e9-e12) reach no query and carry the lines (results below). For the 6 reach edits: With P2C on, those queries had no capq/capqc lines, so the replay fell back to the chainer for them (p2c_dropped=40). The fast answer then ran for more than 600 s (rc=124). The fix is in fe_rebuild.py: for a reach edit with no carry, gen_lazy and mk_replay run with CETTAPACK_P2C=0, so the replay closes those queries from its own cap lines (the row field p2c0 records this). This is a choice inside the fast path only. The serving default stays P2C/P2D on, and so does the reference. fe_verify.py runs the plain chainer with P2C/P2D on and compares its answer lines with the fast answer (ans_agree), on top of the byte gate (agree). Not-reached (carried) edits are unchanged: they carry the base P2C/P2D lines.

So this does not literally "stop pinning P2C=0" for reach edits. It pins P2C=0 only while building the replay, where the P2C lines can't be carried anyway, and checks the answers against the P2C/P2D-on chainer. If cos wants reach edits to produce the capq/capqc lines themselves, the cost is a whole-file capture per edit (about 23 min on w4), which defeats the fast path.

Results with P2C/P2D on as the reference:
- w4, the 6 reach edits (e3, e16-e20; out/v3/w4_gate.jsonl): 6 of 6 agree and ans_agree, C export.
- w4, the 8 carried edits (e0-e2, e4, e9-e12; out/v3/w4_carried_gate.jsonl): 8 of 8 agree (replay_bytes, gate with P2C/P2D on) and ans_agree (52440-52441 answer lines, rc 0 on both sides), C export.
- So all 14 covered w4 edits agree, 0 wrong.
- Non-w4, all 67 covered edits rerun with this code (out/v3/gate_p2c0_nonw4.jsonl): 67 of 67 agree. 45 are answer_lines mode, where agree is the answer-line compare. Caveat: in all 45 of those rows both the fast answer and the plain chainer exit rc=1 (machine_failure_inversion 12, toothbrush 12, direct 7, smokes 7, raveninduction 4, raveninduction_implication_pettachainer 3). So the compare covers the output up to the point where both runs abort, and it shows they abort the same way, not that a complete answer matches. 13 are replay_bytes mode with ans_agree=True. 9 are carried, no-reach s0_w3_benchgen edits that keep the P2C lines (p2c0 off).

| w4 edit | rebuild s (export s, C) | answer s | first answer s | plain chainer s |
|---|---|---|---|---|
| e3 | 22.7 (2.6) | 2.9 | 25.6 | 1273 |
| e16 | 22.4 (2.9) | 2.4 | 24.8 | 1332 |
| e17 | 24.0 (2.6) | 3.1 | 27.1 | 1375 |
| e18 | 26.5 (5.7) | 2.5 | 28.9 | 1386 |
| e19 | 20.2 (2.8) | 2.7 | 22.9 | 1465 |
| e20 | 21.2 (4.0) | 8.5 | 29.6 | 1415 |
| e0 (carried) | 15.8 (2.7) | 8.3 | 24.1 | 1043 |
| e1 (carried) | 16.2 (2.6) | 2.5 | 18.7 | 1090 |
| e2 (carried) | 14.4 (2.8) | 2.9 | 17.4 | 998 |
| e4 (carried) | 16.1 (3.1) | 2.5 | 18.5 | 1009 |
| e9 (carried) | 12.3 (2.7) | 2.3 | 14.6 | 1062 |
| e10 (carried) | 11.8 (2.7) | 2.6 | 14.5 | 980 |
| e11 (carried) | 13.9 (2.6) | 2.4 | 16.3 | 996 |
| e12 (carried) | 15.7 (2.8) | 3.0 | 18.7 | 1001 |

w4 first answer (rebuild + answer), before (fe-followups, out/fast_w4_fu.jsonl) -> after, on the same edits:
- all 14 covered edits: median 65.4 s, max 99.1 s -> median 20.8 s, max 29.6 s.
- the 6 reach edits: median 66.3 s, max 99.1 s -> median 26.3 s, max 29.6 s.
- the 8 carried edits: median 65.4 s, max 77.2 s -> median 17.9 s, max 24.1 s.
(Review 1 noted that the earlier line compared the 14-edit before set with the 6-edit after set; this is fixed.)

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
| Non-w4 covered edits, gate vs fast path, P2C on | out/v3/gate_p2_nonw4.jsonl; rerun with v3b code out/v3/gate_p2c0_nonw4.jsonl | 67 of 67 agree, 0 wrong (both runs) |
| w4 covered edits (all 14), gate vs fast path, P2C on + C export | out/v3/w4_gate.jsonl (6 reach), out/v3/w4_carried_gate.jsonl (8 carried) | 14 of 14 agree and ans_agree (answer lines vs plain chainer, P2C/P2D on), 0 wrong |
| w3 carried edits, answer-lines recheck | out/v3/w3_carried_ans.jsonl | 9 of 9 ans_agree (5199-5200 lines) |
| w4 first answer (rebuild + answer), before -> after, same 14 edits | out/fast_w4_fu.jsonl -> out/v3/w4_gate.jsonl + w4_carried_gate.jsonl | before median 65.4 s, max 99.1 s; after median 20.8 s, max 29.6 s (reach 6: 66.3/99.1 -> 26.3/29.6) |
| No-reach gate time on the serving path, before -> after | out/v3/gate_p2_nonw4.jsonl | before: gate in line, median 88.6 s, max 99.4 s (n=9); after: 0 s on the serving path (answer median 0.39 s, max 2.9 s), with the gate in the background at nice 19 |
| Forced DIFF drops the entry and replay | out/v3/p2diff.log | dropped, revoked, next route full |
| C export byte-equal to Python | out/v3/cexport_cmp.log | 308 of 308 |
| Flags off (accept.sh RUNS=3, HEAD 6bc734a) | out/v3/acc_off.log, .summ | 13 of 13 files PASS in each of 3 runs (39/39 replay_vs_plain=PASS). capture_expanded is EQ everywhere except s0_w2_wmtm, which reports '-' because it is chainer-only, the same as the fe-followups baseline. The later v3b commits (752ad70, 7146145, 7a46c8f) touch only bench/sc-fe tools and data, not the flags-off path |

## 6. Review 1 fixes (rev 2)

- The w4 claims now cover all 14 covered w4 edits, not just the 6 that reach queries. The earlier text said every covered w4 edit reaches all queries, which was wrong: 8 (e0-e2, e4, e9-e12) reach no query and carry the P2C/P2D lines. All 8 were run through the gate with P2C/P2D on and checked for matching answer lines against the plain chainer: 8 of 8 agree (out/v3/w4_carried_gate.jsonl; about 22-25 min gate and 16-18 min plain run per edit).
- The before -> after first-answer numbers now use the same set of edits: 14 edits 65.4/99.1 -> 20.8/29.6 s (median/max), and the 6 reach edits 66.3/99.1 -> 26.3/29.6 s.
- The 9 carried w3 edits (replay_bytes, P2C lines kept) also got the answer-lines check: 9 of 9 match (out/v3/w3_carried_ans.jsonl).
- Caveat added: all 45 answer_lines rows in the non-w4 rerun have rc=1 on both sides (section 2b).
- fe_verify now also checks answers for carried edits (commit 9ecbc4b), and verdicts_v3b.tsv and its flags are committed.
