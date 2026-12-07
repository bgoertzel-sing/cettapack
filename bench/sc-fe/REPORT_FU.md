# t-2026-12-07-cettapack-sc-fe-followups: report

## Summary

The v2 review asked for two follow-ups. First, tighten the budget rule and gate one edit that reuses a budget. Second, explain the w4 b1 regression before building anything on the per-query-gate proposal. Both are done on branch hive/t-2026-12-07-cettapack-sc-fe-followups (local; push needs a key with write access), based on cettapack main 04497e2.

**Budget rule (finding 1).** fe_check now refuses any change to an existing query's budget. The verdict is `query_budget_change:KB:OLD->NEW`, including 300->200 where 200 is another query's budget. Run end to end through route1a with the fast path on, existential_residual 300->200 now takes the full 1a rebuild, and its answer is byte-equal to the plain chainer's. Main's fe_check still calls the edit covered and serves it fast; its gate happened to agree on this edit. The full verdict table (294 rows) is unchanged from r2, and the adversarial set passes 18/18 (v2's 14 plus 4 budget fixtures).

**w4 b1 regression (finding 2).** The cause: b1 read the memo as 39,920 separate per-key files, each a cold read. That cost 849 s median in r2 (profiled cold at 1,053 s of reads). The memo is now one append-only memo.pack, and cold b1 takes 1.3-3.4 s. The w4 first answer dropped from 893 s median (r2) to about 65 s. Most of what remains is the KB export at about 52 s, so the next speed-up is the C export that accept_p2d already uses, not a per-query gate.

**Regression found on main.** Since PR 33, P2C/P2D are on by default. They add capw/capqc capture lines that the fast path cannot produce, so every fast replay differed from its gate and the w4 first answer timed out. The fast path and its gate now pin CETTAPACK_P2C=0.

Still open: the w4 fast set ran without gates (one w4 gate is a 24-38 min chainer run); a gated sample is reported below. Fast-path support for P2C/P2D is a separate piece of work.

## Commits (on 04497e2)

- 32f24de: fe_check `budget_changed()` refuses any budget change on an existing query (a query added with a reused budget stays covered). The memo is one append-only `memo.pack` (b1 used to be 39,920 cold per-key file reads). Also: the b1 profiler `fe_b1prof.py`, the `FE_EVICT`/`FE_PRESEEDED` knobs in fe_gate_all, the budget fixtures in fe_adv, and `out/verdicts_fu.tsv` (294 rows, equal to verdicts_r2.tsv).
- 0baf0f4: the fast path (gen_lazy, mk_replay in fe_rebuild) and its gate (mk_replay in fe_verify) pin `CETTAPACK_P2C=0`. Also: rebuild sub-step timings (export/proofs/gen/b1/mkreplay), and the budget reason now has no spaces.
- bf45577: `fe_budget_e2e.sh` (the reused-budget edit through route1a), `out/budget_e2e.txt`, and `out/adv_fu.jsonl`.
- 1be217a: `fe_base --memo` now seeds the memo that fe_rebuild reads (finding 7: the sharded layout nothing read is removed), plus `out/r1/README.txt` (finding 4).

## 1. Budget rule (review finding 1)

The rule in v2 refused a budget only when no base query on that KB used the value. The new rule refuses any budget change on a query that already exists, matched by pattern. A new query that reuses an existing budget is still covered, because it adds a separate search.

Adversarial set (out/adv_fu.jsonl, 18 cases): all 18 verdicts are as expected, and all 4 covered cases pass their gate (exists_rule_ctv, exists_body_functor_fact, and er_new_query_reused_budget in replay_bytes mode; inversion_only_functor_tv in answer_lines mode). Against adv_r2.jsonl the only change is the reason text on query_budget_change (`query_budget:smokesKb` -> `query_budget_change:smokesKb:500->5`). The new fixtures, er_query_budget_300_to_200, _300_to_301 and _pattern_and_budget, are all not_covered.

Router end to end (out/budget_e2e.txt; existential_residual, the first KnownWitnessDisjunction query changed 300 -> 200):

| fe_check | check | route | answer |
|---|---|---|---|
| new | not_covered `query_budget_change:existentialExampleKb:300->200` | full (capture_rc 0), total 2.8 s | byte-equal to the plain chainer |
| main | covered | fe_fast, total 3.6 s | background gate agrees (replay_bytes, 3.1 s) |

The main rule's gate agreed on this edit. The divergence source the review named is not triggered here, but the new rule no longer relies on that.
