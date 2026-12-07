# t-2026-12-07-cettapack-sc-fe-followups: report

## Summary

The v2 review asked for two follow-ups. First, tighten the budget rule and gate one edit that reuses a budget. Second, explain the w4 b1 regression before building anything on the per-query-gate proposal. Both are done on branch hive/t-2026-12-07-cettapack-sc-fe-followups (local; push needs a key with write access), based on cettapack main 04497e2.

**Budget rule (finding 1).** fe_check now refuses any change to an existing query's budget. The verdict is `query_budget_change:KB:OLD->NEW`, including 300->200 where 200 is another query's budget. Run end to end through route1a with the fast path on, existential_residual 300->200 now takes the full 1a rebuild, and its answer is byte-equal to the plain chainer's. Main's fe_check still calls the edit covered and serves it fast; its gate happened to agree on this edit. The full verdict table (294 rows) is unchanged from r2, and the adversarial set passes 18/18 (v2's 14 plus 4 budget fixtures).

**w4 b1 regression (finding 2).** The cause: b1 read the memo as 39,920 separate per-key files, each a cold read. That cost 849 s median in r2 (profiled cold at 1,053 s of reads). The memo is now one append-only memo.pack, and cold b1 takes 1.3-3.5 s (median 1.6 s). The w4 first answer dropped from 901 s median (r2) to 65 s (max 99 s). Most of what remains is the KB export at about 54 s, so the next speed-up is the C export that accept_p2d already uses, not a per-query gate.

**Regression found on main.** Since PR 33, P2C/P2D are on by default. They add capw/capqc capture lines that the fast path cannot produce, so every fast replay differed from its gate and the w4 first answer timed out. The fast path and its gate now pin CETTAPACK_P2C=0.

**Acceptance (section 6).** With the flag off, accept.sh passes 13 of 13 files in each of 3 runs. With the fast path on, every covered edit was re-gated against the plain chainer: 79 of 79 non-w4 and 14 of 14 w4 agree.

**Per-query gate (section 3).** Of 93 covered edits, 17 reach no query and 76 reach every query of their file; none reach only some. So a per-query gate can only skip the gate entirely, for the no-reach edits (8 of 14 on w4, about 31 min each); it saves nothing on the rest, because on w4 all 20 queries reach the same 7 functors (the whole KB). Its precondition, that a no-reach edit leaves the base output unchanged, held on all 17 no-reach edits (9 non-w4, 8 w4).

Still open: fast-path support for P2C/P2D (a separate piece of work), and the push (the deploy key has no write access).

## Commits (on 04497e2)

- 32f24de: fe_check `budget_changed()` refuses any budget change on an existing query (a query added with a reused budget stays covered). The memo is one append-only `memo.pack` (b1 used to be 39,920 cold per-key file reads). Also: the b1 profiler `fe_b1prof.py`, the `FE_EVICT`/`FE_PRESEEDED` knobs in fe_gate_all, the budget fixtures in fe_adv, and `out/verdicts_fu.tsv` (294 rows, equal to verdicts_r2.tsv).
- 0baf0f4: the fast path (gen_lazy, mk_replay in fe_rebuild) and its gate (mk_replay in fe_verify) pin `CETTAPACK_P2C=0`. Also: rebuild sub-step timings (export/proofs/gen/b1/mkreplay), and the budget reason now has no spaces.
- bf45577: `fe_budget_e2e.sh` (the reused-budget edit through route1a), `out/budget_e2e.txt`, and `out/adv_fu.jsonl`.
- 1be217a: `fe_base --memo` now seeds the memo that fe_rebuild reads (finding 7: the sharded layout nothing read is removed), plus `out/r1/README.txt` (finding 4).
- caf515e: budget end to end (fe_budget_e2e.sh, out/budget_e2e.txt), adversarial 18/18 (out/adv_fu.jsonl), b1 profile (out/b1_profile.txt).
- c802b4e, 2e4415e, 3e4a68e: fe_gate_all keeps each gate capture (OUT.keep/) for the per-query check; w4 before/after (out/fast_w4.jsonl); fe_pq_check.py; report.
- 12c4e89: fe_pq_check unwraps Exists conclusions as fe_check.c does (fixes a false BROKEN on existential_residual e16).
- c964458: gate results (out/gate_fu_nonw4.jsonl 79/79, out/gate_fu_w4.jsonl 14/14), precondition logs (out/pq_*.log), flag-off acceptance (out/acc_off.*), acceptance table and Summary.

## 1. Budget rule (review finding 1)

The rule in v2 refused a budget only when no base query on that KB used the value. The new rule refuses any budget change on a query that already exists, matched by pattern. A new query that reuses an existing budget is still covered, because it adds a separate search.

Adversarial set (out/adv_fu.jsonl, 18 cases): all 18 verdicts are as expected, and all 4 covered cases pass their gate (exists_rule_ctv, exists_body_functor_fact, and er_new_query_reused_budget in replay_bytes mode; inversion_only_functor_tv in answer_lines mode). Against adv_r2.jsonl the only change is the reason text on query_budget_change (`query_budget:smokesKb` -> `query_budget_change:smokesKb:500->5`). The new fixtures, er_query_budget_300_to_200, _300_to_301 and _pattern_and_budget, are all not_covered.

Router end to end (out/budget_e2e.txt; existential_residual, the first KnownWitnessDisjunction query changed 300 -> 200):

| fe_check | check | route | answer |
|---|---|---|---|
| new | not_covered `query_budget_change:existentialExampleKb:300->200` | full (capture_rc 0), total 2.8 s | byte-equal to the plain chainer |
| main | covered | fe_fast, total 3.6 s | background gate agrees (replay_bytes, 3.1 s) |

The main rule's gate agreed on this edit. The divergence source the review named is not triggered here, but the new rule no longer relies on that.

## 2. w4 b1 regression (review finding 2)

I profiled b1 alone on the w4 base (`fe_b1prof.py`; 39,920 static compileadd forms, all memo hits):

| memo layout | run | key | exists | read | lookups > 50 ms | max lookup |
|---|---|---|---|---|---|---|
| per-key files (v2) | cold | 0.8 s | 5.3 s | 1,053 s | 2,665 | 1.35 s |
| per-key files (v2) | immediate re-run | 0.8 s | 1.0 s | 775 s | 846 | 0.16 s |
| memo.pack (new) | cold, evicted | 0.04 s | 0.02 s | 0.85 s | 0 | - |

So the time goes into opening and reading 39,920 small files, about 19-26 ms each on this host under load 8-13, and a re-run barely helps. It is not KB export and not memo misses (0-1 per edit). r1's 1.9-2.6 s for the same step is not reproduced on this host. My guess (not verified) is that r1 ran while the memo files were still in page cache and the host load was lower. The fix removes the per-file cost either way: the memo is read with one sequential read of memo.pack, appends are made under a lock, and revoking an entry appends a tombstone line.

w4 fast set (out/fast_w4.jsonl; all covered w4 edits; cold memo before each rebuild (FE_EVICT); no gate):

**Before and after on the w4 covered edit set** (fe_fu_w4table.py; before = v2's out/gate_r2_w4.jsonl, after =
out/fast_w4_fu.jsonl). In the after run, fe_gate_all.py with FE_EVICT=1 evicts the memo from the page cache
before every rebuild, the worst case, which is what a gate run leaves behind. FE_NOGATE=1 was set because the
gates run separately (section 5). Load was 11-13 during the after run and 6-7 during v2's. On edit 0, after shows
0 misses because the memo already held that form from an earlier aborted run.

| edit | op | b1 before s | miss | b1 after s | miss | first answer before s | first answer after s | after: export / gen / mk_replay / answer s |
|---|---|---|---|---|---|---|---|---|
| 0 | replace | 2.9 | 1 | 1.3 | 0 | 47 | 72.9 | 58.1 / 6.4 / 4.1 / 2.8 |
| 1 | replace | 310.8 | 1 | 1.8 | 1 | 358 | 77.3 | 65.2 / 2.9 / 1.5 / 5.6 |
| 2 | replace | 988.7 | 1 | 3.4 | 1 | 1019 | 60.7 | 48.6 / 4.7 / 1.5 / 2.4 |
| 3 | replace | 920.2 | 1 | 1.8 | 1 | 968 | 60.4 | 50.9 / 3.5 / 1.5 / 2.4 |
| 4 | replace | 829.9 | 1 | 3.2 | 1 | 868 | 61.7 | 48.3 / 3.8 / 2.4 / 3.4 |
| 9 | delete | 1114.6 | 0 | 1.4 | 0 | 1169 | 63.3 | 52.0 / 2.7 / 3.4 / 2.7 |
| 10 | delete | 317.6 | 0 | 1.6 | 0 | 363 | 64.9 | 52.3 / 4.2 / 2.5 / 3.7 |
| 11 | delete | 1102.5 | 0 | 1.5 | 0 | 1147 | 66.1 | 55.9 / 2.6 / 3.0 / 2.9 |
| 12 | delete | 984.8 | 0 | 1.4 | 0 | 1029 | 70.5 | 60.2 / 2.7 / 1.6 / 4.4 |
| 16 | delete | 851.5 | 0 | 1.4 | 0 | 909 | 77.4 | 64.6 / 4.5 / 1.5 / 4.5 |
| 17 | delete | 555.3 | 0 | 1.8 | 0 | 598 | 59.7 | 49.5 / 4.3 / 1.5 / 2.4 |
| 18 | delete | 300.2 | 0 | 1.2 | 0 | 347 | 59.0 | 47.8 / 3.0 / 1.5 / 5.2 |
| 19 | insert_after | 1055.6 | 0 | 1.3 | 0 | 1100 | 72.2 | 59.0 / 3.7 / 1.5 / 6.2 |
| 20 | insert_after | 845.6 | 0 | 3.5 | 0 | 893 | 99.3 | 76.4 / 6.3 / 3.8 / 8.1 |

median b1 s: before 848.6, after 1.6 (n=14)

median first answer s: before 901.1, after 65.5 (n=14)

median export s after: 54.1; answer rc after: [0]

b1 drops from a median 849 s to 1.6 s. The median first answer drops from 901 s (15 min) to 65.5 s, and every
answer has rc 0. The remaining time is export_kb3 (section 4).

A second regression on main (P2C/P2D replay lines) also affected w4; see section 5.

## 3. Per-query gate

The v2 proposal: re-run the plain chainer only on the queries an edit can reach in the base's relevance map, and keep
the verified base answers for the others. Its precondition is that a query's search stays inside its relevance
cone, shown against whole-file gate results before switching.

Reach, computed by fe_pq_check.py from the base fesig.txt (functor-level R(q)) and each covered edit's head
functors:
- w4, 14 covered edits:
  - 8 reach **0 of 20 queries**: e0-2, e4 and e9-12. They change meta facts (BenchNoiseForwardRule,
    BenchNoiseBackRule, BenchPLNAtom) that no query's cone contains.
  - 4 reach **all 20**: e3 (BenchFact), e16-18 (NoiseForward/NoiseDeadEnd rules).
  - 2 add a query: e19-20.
- On w4 a per-query gate would therefore skip the 31 min gate entirely for 8 of 14 edits. It would save nothing on
  the other 6, because all 20 query cones are the same 7 functors of the one KB and cover every rule.
- All 93 covered edits (out/pq_reach_fu.txt): 17 reach no query (8 on w4, 9 on w3) and 76 reach every query of
  their file. None reaches only some queries: on these programs the functor-level cones of all
  queries in a file coincide.

**Precondition on data.** For each edit that reaches no query, fe_pq_check.py compares the kept whole-file gate
output (FE_KEEP captures) with the base capture: the output must be unchanged, or a per-query gate would have kept a
stale answer.
- Non-w4, 79 covered edits: the 9 no-reach edits (all on w3) are checked, and the precondition holds on all 9.
- w4, 14 covered edits (out/pq_w4.log): the precondition holds on all 8 no-reach edits (e0-e2, e4, e9-e12).
- A first run reported one break, existential_residual e16 (delete the dogChasesCat rule). It was a bug in
  fe_pq_check.py, not in the precondition: head() took `Exists` as the rule's head, but fe_check.c unwraps an Exists
  conclusion to its body (Cat, Chases). Both of those are in every query's cone. Fixed by using the same unwrapping
  as fe_check.c's prem_heads. (Pre-fix run kept as out/pq_nonw4_prefix.log.) Now e16 reaches 5/5 queries and is not a no-reach edit. This is the precondition's
  main risk: the reach computation must use exactly the functor rules the relevance map was built with.

## 4. Slowest remaining step on the edit path, and its replacement

After the b1 fix, a w4 first answer is about 58-72 s at load 12-13. Of that, export_kb3.py (the python export of
the whole 7 MB edited program into dag/map) takes 48-65 s (median 52 s). gen_lazy takes 3-6 s, mk_replay 1.5-4 s,
b1 1.3-3.4 s, the answer 2.4-6.2 s, the check under 0.4 s and proof_proto2 under 0.1 s. So **the slowest step is
the python re-export**.

Proposed replacement: the C export already in main (`t_cc cc`, cpx_exp.c, used by accept_p2d.sh's cold path) as
the cheap foreground step, and export_kb3.py in the background next to the gate as the check:
- Measured on the w4 edit 0 program: `t_cc cc` gives export_ms=1138 and sig_ms=1262, 2.5 s wall, against 58 s for
  export_kb3.py on the same file. Its kb.dag is byte-equal to the python dag. With the r1 t_cc binary used here,
  kb.map differs only in the query lines: `Q 0 kb ...` instead of P2A's per-query snapshot names `Q 0 kb@q0 ...`.
  That binary predates P2A. accept_p2d.sh's EXPORTCMP line is main's check that its current t_cc build matches the
  python export byte for byte. A first w4 answer would then be about 15 s at this load instead of about 65 s.
- The check is never dropped. The background job runs export_kb3.py on the same program and compares dag and map
  bytes. On any difference it revokes exactly as a gate mismatch does: program sha, memo entries and served
  replay, then the full path. It runs before or with the whole-file gate, under the same flock.
- Not built here: it needs main's t_cc rebuilt in the image, and the export call sits next to the P2E files
  (accept_p2d.sh) that protocosmopopos owns.

The background whole-file gate (about 31 min on w4) stays the longest step overall, but it is off the answer path.
Section 3 covers what a per-query gate could save on it.

| edit | class | check ms | export s | gen s | b1 s | mk_replay s | rebuild s | answer s | first answer s | r2 b1 s | r2 first answer s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | tv | 24.6 | 58.1 | 6.4 | 1.3 | 4.1 | 70.1 | 2.8 | 72.9 | 3 | 47 |
| 1 | tv | 190.9 | 65.2 | 2.9 | 1.8 | 1.5 | 71.6 | 5.6 | 77.2 | 311 | 358 |
| 2 | tv | 12.2 | 48.6 | 4.7 | 3.4 | 1.5 | 58.3 | 2.4 | 60.7 | 989 | 1019 |
| 3 | tv | 41.4 | 50.9 | 3.5 | 1.8 | 1.5 | 58.0 | 2.4 | 60.4 | 920 | 968 |
| 4 | tv | 85.8 | 48.3 | 3.8 | 3.2 | 2.4 | 58.2 | 3.4 | 61.6 | 830 | 867 |
| 9 | fact_rm | 314.2 | 52.0 | 2.7 | 1.4 | 3.4 | 60.3 | 2.7 | 63.0 | 1115 | 1169 |
| 10 | fact_rm | 139.1 | 52.3 | 4.2 | 1.6 | 2.5 | 61.1 | 3.7 | 64.8 | 318 | 363 |
| 11 | fact_rm | 11.4 | 55.9 | 2.6 | 1.5 | 3.0 | 63.2 | 2.9 | 66.1 | 1103 | 1147 |
| 12 | fact_rm | 13.2 | 60.2 | 2.7 | 1.4 | 1.6 | 66.0 | 4.4 | 70.4 | 985 | 1029 |
| 16 | rule_rm | 373.6 | 64.6 | 4.5 | 1.4 | 1.5 | 72.6 | 4.5 | 77.0 | 852 | 909 |
| 17 | rule_rm | 13.5 | 49.5 | 4.3 | 1.8 | 1.5 | 57.3 | 2.4 | 59.7 | 555 | 597 |
| 18 | rule_rm | 190.6 | 47.8 | 3.0 | 1.2 | 1.5 | 53.7 | 5.2 | 58.8 | 300 | 347 |
| 19 | query_add | 70.9 | 59.0 | 3.7 | 1.3 | 1.5 | 65.9 | 6.2 | 72.1 | 1056 | 1099 |
| 20 | query_add | 162.7 | 76.4 | 6.3 | 3.5 | 3.8 | 91.0 | 8.1 | 99.1 | 846 | 893 |

Medians over 14 edits: export 54.1 s, b1 1.6 s (r2: 849 s), rebuild 62.1 s, first answer 65.4 s (max 99.1 s; r2: median 901 s, max 1169 s). answer_rc 0 on all; memo_miss max 1.

Where the time goes now: export_kb3 (python) about 54 s of the about 62 s rebuild (medians) at load 12-14. accept_p2d.sh already does this export in C inside t_cc cc and checks it byte-equal to export_kb3; switching fe_rebuild to it is the next step for the w4 first answer. A per-query gate does not address this cost.

## 5. Regression on main: P2C/P2D lines break the fast path

On main 04497e2, P2C/P2D are on by default (PR 33). With them on, gen_lazy/mk_replay emit writer-effect and closed-query capture lines (`capw`, `capqc`), and only a whole-file capture produces those. The fast path builds its replay from the static compileadd caps alone, so it cannot produce them. Two effects showed up. On w4, edit 0's first answer from the fast replay timed out at 600 s (rc 124; that run was discarded and redone after the fix). On the adversarial set, every fast replay differed from its gate, which would revoke every covered edit. The fix: fe_rebuild runs gen_lazy and mk_replay with `CETTAPACK_P2C=0` (`FE_ENV`), and fe_verify's gate mk_replay does the same. That gives the same replay format as at v2's base. After the fix, w4 edit 0 answers in 2.8-7.6 s, and the 4 covered adversarial gates agree. The flag-off router path (route1a without CETTAPACK_FAST_EDIT) and accept_p2d.sh are untouched. Making the fast path produce P2C/P2D lines is separate work and is not done here.

## Review findings 3-7

- 3 (summary figures not from the table): every number in this report comes from a committed file in out/ or from the profile logs quoted above.
- 4: out/r1/README.txt states that verdicts_run4.tsv is an r2-rule run and not the r1 verdicts.
- 5 (the forced mismatch is detected through the prepended test): not changed here.
- 6 (flag-off acceptance at HEAD): no production-path file changed (all edits are under bench/sc-fe), so flag off is still main's behaviour.
- 7: fe_base --memo now seeds memo.pack through fe_rebuild.seed. Checked on existential_residual: 10 entries put, and the b200 rebuild has memo_miss 0. route1a still does not seed FE_MEMO itself; the operator seeds it once with fe_base --memo.

## 6. Acceptance

| Check | Data | Result |
|---|---|---|
| Flag off (accept.sh, RUNS=3, HEAD of this branch) | out/acc_off.log | 13 of 13 files PASS in each of 3 runs (39/39 replay_vs_plain=PASS, capture_expanded_vs_plain=EQ) |
| Non-w4 covered edits, whole-file gate vs fast path | out/gate_fu_nonw4.jsonl | 79 of 79 agree |
| w4 covered edits, whole-file gate vs fast path | out/gate_fu_w4.jsonl | 14 of 14 agree (chain.sh finished 11:19) |
| Per-query precondition (no-reach edits keep the base output) | out/pq_nonw4.log, out/pq_w4.log | non-w4 9 of 9 held; w4 8 of 8 held (17 of 17 overall) |

