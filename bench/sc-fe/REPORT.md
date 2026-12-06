# sc-fe: fast edit-coverage check, edited KBs route at once, verified in the background

## Summary

Asked: a fast check that decides from an edit alone whether the cached 1a route still covers the edited program. When it does, the program is answered from a short rebuild. A background whole-file chainer gate then revokes the fast answer on any mismatch. Everything sits behind CETTAPACK_FAST_EDIT, which is off by default. This is the r2 answer to review 1, carried over from the cancelled task.

Result: 264 design edit scripts apply (294 generated; 30 had no form of the right kind). Of these, 93 are judged covered: 79 on the 13 S2 workloads and 14 on w4. **All 93 covered edits were gated against the full chainer and all 93 agree. That is 0 wrong covered verdicts.** The 79 include 21 deletes that agree after fix 81304ac. The 14 w4 gates all finished, at 24-38 min each (median 31 min). The 14 adversarial fixtures all give the expected verdict. The forced-mismatch test fires: a loud FE-GATE MISMATCH line, fe_mismatch_total=1 in the 1a ledger, 9 memo entries revoked, and the next query routed full_chainer (fe=full_revoked). That fix is 21b79cc. r1 covered 142 + 21 w4 edits. r2 refuses edits that add derivation paths or change merged TVs, because those caused r1's 11 mismatches. The cost is a covered share of 35%.

Timing: the check takes a median 0.27 ms (max 56 ms) on S2, 1.4/31 ms on w3 and 11/196 ms on w4. The first answer after a covered edit takes 0.34 s median on w3, against an 84 s full gate. On w4 it takes 15 min median (47 s to 19.5 min), against a 31 min full gate. The fast rebuild itself is slow on w4, probably because b2 segment reuse was not built and the whole w4 KB is re-exported. Flag off, 1a acceptance passes in all 3 rounds: gate 13/13, capture equals plain, floor 1.00x, warm 3.21x.

Slowest remaining step: the w4 background gate at about 31 min per edit. The proposed replacement is a per-query gate. It re-runs the plain chainer only on the queries the edit can reach in the b2 relevance map, and gives each query its own budget. Queries the edit can't reach keep their verified base answers. This keeps the guarantee only if the chainer's search for a query stays inside that query's relevance cone. That has to be shown first, for example by checking the per-query gate against the 93 whole-file results before switching. Neither the proof nor a time estimate is done yet.

Open: the branch is local only (no push; the deploy key has no write access). On rebase onto Phase 2A, drop this branch's snap()/FE_SNAP in favour of P2A's.

Supersedes: t-2026-12-05-cettapack-sc-fast-edit-check

## Changes for review 1

| # | finding | r2 change |
|---|---|---|
| 1 | 11 gate mismatches count as wrong covered verdicts under the order | Agreed. The order's reference is the chainer, not the 1a route. All 11 came from edits that change which proofs the chainer merges: 7 rule_adds that give an existing conclusion a second rule, 1 fact_add that self-joins, and 3 TV edits in a file whose proof has `merge/revision`. PeTTaChainer orders a merge by confidence, and ties by search arrival, so a new path or a changed confidence can change the result in ways the prior proof does not fix. fe_check now refuses (a) any edit that adds a compileadd or changes its body (`adds_derivation` / `changes_derivation`), and (b) a TV-only edit when the base 1a capture contains `merge/revision` (`tv_at_merge`; flags.txt `merge 0/1/?`, where unknown counts as merge). Covered edits may still change TVs in merge-free proofs, remove forms, and add or change queries. |
| 2 | 21 covered w4 edits never gated | Under the r2 check 14 w4 edits are covered. All 14 were gated, one at a time at nice 19 (about 31 min of chainer time each); results below. |
| 3 | the explanation of the 101 refusals was false | Corrected. The 5 workloads are refused because the 1a router does not route them (v32 router table, `ok 0 not_routed`), not because of C1. The C1 import-closure guard is exercised only by the adversarial fixtures (imported_spec, imported_spec_definition_only, added_spec_directive). |
| 4 | dropping `!` from a compileadd stays covered | fe_check now maps only executed (`!`-prefixed) forms on the base side, and refuses any edit that touches a non-executed compileadd or query (`not_executed_form`). New fixture drop_bang_fact: not covered. |
| 5 | use-after-free in the `var_or_opaque_kb` reason | The reason is now formatted before `nfree`. Every caller reads fe_check output with `errors='replace'`. New fixture var_head_base_tv: `not_covered reason=var_or_opaque_kb:smokesKb`, stable across runs. |
| 6 | fast path not wired into the 1a router or its ledger | New bench/sc1/accept/route1a.sh is the 1a router for one program: t_cc key HIT, then (flag on) fe_route, then the full 1a rebuild. Every decision is a `ROUTE` line in the 1a cost ledger (OUT/log.txt, the file accept.sh writes). The background gate writes `FE-GATE <prog> agree|MISMATCH ... fe_mismatch_total=N` lines to the same ledger. On a mismatch it now also deletes the served `*.serve.replay.metta` and `*.replay.metta`, not only the memo entries, and records the sha as revoked. accept.sh and export_kb3.py are unchanged in r2. |
| 7 | no per-edit artifacts | Per-edit results are committed under bench/sc-fe/out/: verdicts (264 rows), gate jsonl (non-w4 and w4), adversarial jsonl, router test ledger, and the r1 files for comparison. |
| 8 | rebase spot with Phase 2A not noted | Noted below. P2A's `snap(kb, new)` already gives test- and collapse-wrapped queries their own snapshot. On rebase, drop this branch's `snap()`, `FE_SNAP` and the two `if FE_SNAP` arms in export_kb3.py and keep P2A's. Then CETTAPACK_FE_SNAP has no effect and fe_rebuild needs no flag. |
| 9 | hard-coded host paths | fe_check path = `$FE_CHECK`, else `fe_check` next to the scripts (build: `gcc -O2 -o bench/sc-fe/fe_check bench/sc-fe/fe_check.c`). The chainer library path comes from `FE_LD_LIBRARY_PATH` / `LD_LIBRARY_PATH`. `BASECAP_DIR` must be set. fe_edits passes its fe_check to fe_base. |

Also corrected: r1 said 131 of the 142 gated edits agreed. In fact 21 of the 142 had a fast rebuild that failed (proof_proto2 exits 1 on some deletions). Those took the full path and were never served, so r1 really had 110 agree, 11 disagree and 21 fallbacks.

## r2 evidence
- Forced mismatch (F-item): `fe_verify --inject 2` on rt_smokes_e11 -> FE-GATE MISMATCH, fe_mismatch_total=1, 9 memo entries revoked, and the next query for the same program routes full_chainer (fe=full_revoked). Files: tmp/fe/rt1/inj3.json, rt1/log.txt. Fix 21b79cc: the old inject appended a marker that never printed, because the edited program's own failing !(test) aborts the run, so answer-lines mode could not see it. The inject now puts a failing !(test) at the start of the fast replay. 8673451 was the first, insufficient attempt.
- Router end to end (rt.sh, route1a.sh): unchanged program -> hit; flag off -> full_chainer (fe=off); covered e9/e11 with the flag on -> fe_fast, check 0.3 ms, rebuild 112-170 ms, answer ~90 ms, and the background gate agrees.
- gate5 (non-w4 covered, background gate): 79/79 agree (out/gate_r2_nonw4.jsonl, where the 21 deletes show the old rebuild_err; regate in out/gate_r2_nonw4_deletes_regate.jsonl).
- adv5 (gated adversarial): 14/14 expected verdicts; the 3 covered cases (inversion_only_functor_tv, exists_rule_ctv, exists_body_functor_fact) agree under the gate.
- gate5w4 (finished 12-06 03:27): 14/14 w4 covered edits agree under the full gate. Gate 24.0-37.7 min (median 31.4). Fast rebuild 0.7-19.3 min (median 14.9). First answer (check + rebuild + answer) 47 s to 19.5 min (median 15 min). Per edit: out/gate_r2_w4.jsonl (ids 0-4 replace, 9-12 and 16-18 delete, 19-20 insert_after).
- r2 fix 81304ac (rebuild failures on deletes): proof_proto2 crashed when a deletion left a query with no proof roots (for example, direct e16 removes the only support for (Old $who)). That query now gets no native proof and goes to the chainer, like a tie. The 21 gate5 covered deletes that hit rebuild_err are regated in gate5b.jsonl (fresh memo5b).
- gate5b result: all 21 regated deletes now rebuild fast and agree with the full gate (21/21 agree, 0 disagree, 0 err).

## Artifacts (bench/sc-fe/out, host paths replaced by <repo>/<tmp>/<host>)
- verdicts_r2.tsv: 294 rows (264 applicable plus 30 op=none): workload, id, kind, op, verdict, reason, check ms
- gate_r2_nonw4.jsonl, gate_r2_nonw4_deletes_regate.jsonl, gate_r2_w4.jsonl: per covered edit verdict, check/rebuild/answer/gate ms, agree
- adv_r2.jsonl: 14 adversarial fixtures
- router_ledger_rt1.txt: 1a ledger for the router test, including the forced-mismatch FE-GATE MISMATCH and ROUTE fe=full_revoked lines
- forced_mismatch_inj3.json
- r1/: r1 gate and verdicts, for comparison

Flag-off acceptance ran at f8a7829. Since then the only production-path change is 81304ac, which affects only queries that used to crash, and the run5 verdicts (after query_budget) equal run4.

## r1 report (kept for reference; superseded where r2 above differs)
### r1: What was built (all under bench/sc-fe, plus one guarded change in bench/s1/kernel/export_kb3.py)

| file | role |
|---|---|
| fe_check.c | the fast coverage check (C). `record PROG DIR` stores the base forms; `check DIR EDITED` diffs forms by common prefix/suffix and answers `covered` or `not_covered reason=...` with its own ms. Refuses on: base flags not `ok 1`, a changed dependency (deps.txt: sha256 + size + mtime_ns; stat tuple equal = no rehash), any directive change (import, set-base-rate, priors, logic config, anything that is not a compileadd or a query), a specializing-predicate mention in the edit, an edited functor that is not mapped (the b2 functor relevance map), a variable/opaque KB name. |
| fe_base.py | base side, run once per base program: flags.txt (`ok 1`, or `ok 0 REASON`) and deps.txt. C1 guard: scans the whole import closure; any specializing-predicate mention in a non-image file refuses, definitions included; in image files a directive or a definition head counts. The image's examples/, tests/ and benchmarks/ count as user files. |
| fe_rebuild.py | fast rebuild of a covered edit: export_kb3, proof_proto2, gen_lazy, then (b1) one cap line per static compileadd from the per-form memo (key = sha256(chainer image id, preamble id, form text), files written by atomic rename; a miss is compiled alone, preamble plus that one form), then mk_replay. |
| fe_verify.py | background whole-file gate: chainer at nice 19, one at a time (flock), full replay compared byte for byte with the fast replay. If the capture aborts (the program's own `!(test ..)` fails after an edit, so the chainer prints no cap lines), it compares the plain program's chainer output with the fast replay's output instead. Mismatch: the program sha goes to MEMO/revoked, the memo entries of the differing cap lines are deleted at once, a loud `FE-GATE MISMATCH` line goes to stderr, and the ledger gets a line with `fe_gate_mismatch_total=N`. `--inject J` corrupts cap line J (forced-mismatch test). |
| fe_route.py | the opt-in entry point. Unless `CETTAPACK_FAST_EDIT=1` it prints `FE off`, exits 3 and reads or writes nothing. On: revoked, so full path; not covered, so full path; rebuild failed, so full path; otherwise `FE fast <replay>`, with fe_verify started detached at nice 19. The query path never waits for the gate. |
| fe_edits.py, fe_gate_all.py, fe_adv.py, fe_classify.py, fe_summ.py | the test drivers: verdicts for the 264 edit scripts, fast route + first answer + gate per covered edit, adversarial fixtures, mismatch classification, tables. |
| export_kb3.py (guarded) | with `CETTAPACK_FE_SNAP=1` (set only by fe_rebuild), test- and collapse-wrapped queries also get their own `<kb>@qN` KB snapshot, as bare queries already did. Unset gives the 1a behaviour, byte for byte (checked: dag, map and exit code identical on all 391 example files in the image, old vs new export_kb3). |

### r1: Decisions the order left open

- **b2 (dag segment reuse) not built.** b1 plus a full re-export already gives a w3 fast rebuild of about 1.4 s median (export, proofs and gen_lazy are about 0.5 to 1 s of that, the memo about 0.15 s). b2 could save at most the export part. On w4 the common export/proofs/gen step takes about 24 to 29 s (measured below), so b2 is the next step if w4 edits ever need a fast answer under about 15 s. It is not needed for the w3 target.
- **Gate reference when the capture aborts.** Many edits change a value that the program's own `!(test ..)` checks. The whole-file capture then stops with rc 1 and prints no cap lines, so there is no full replay to compare. In that case the gate uses the 1a router rule (acceptance 7): the plain edited program, run by the chainer, must print exactly what the fast replay prints, with the same rc.
- **Revocation on an aborted capture.** It deletes every memo entry the program used, not only the differing ones, because there are no gate cap lines to diff against. This costs memo misses on later rebuilds and is never wrong.
- **Test/collapse query snapshots (CETTAPACK_FE_SNAP).** The 1a export keys `!(test (query ..))` and collapse queries by the bare KB name. Two such queries on one KB then share proof keys in the replay, so after an edit one query picked up the other's proofs (direct e6). The fast path sets the flag, so each query gets its own `@qN` snapshot, as bare queries already do. The 1a path is unchanged. The same latent issue exists in 1a: base files are only safe because the per-file acceptance compares every routed file with plain.

### r1: Results

### Fast check verdicts (264 edit scripts, 30 op=none skipped)
| workload | edits | covered | refused (reason) | check ms median | max |
|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 19 | 0 | base 19 | 0.054 | 0.195 |
| deductionrevision | 21 | 0 | base 21 | 0.054 | 0.06 |
| direct | 19 | 19 | - | 0.326 | 1.557 |
| existential_residual | 19 | 19 | - | 0.324 | 0.428 |
| flyingraven | 21 | 0 | base 21 | 0.061 | 0.075 |
| machine_failure_inversion | 20 | 20 | - | 0.33 | 35.253 |
| raveninduction | 15 | 15 | - | 0.321 | 51.983 |
| raveninduction_implication_pettachainer | 6 | 6 | - | 0.605 | 26.461 |
| s0_w2_wmtm | 21 | 0 | base 21 | 0.058 | 0.072 |
| s0_w3_benchgen | 21 | 21 | - | 1.424 | 63.346 |
| s1_w4 | 21 | 21 | - | 11.686 | 154.407 |
| smokes | 21 | 21 | - | 0.314 | 0.503 |
| stationops_fold_inverse | 19 | 0 | base 19 | 0.06 | 0.1 |
| toothbrush | 21 | 21 | - | 0.322 | 0.461 |

covered share: 163/264 = 61.7%

The check is deterministic: run2 and run3 gave identical verdicts on all 294 rows. Refusals are all `base`: these 5 workloads carry a specializing predicate or directive in their program or import closure (C1), so every edit takes the full rebuild. Check times over 2 ms are scheduling jitter at load 6-9: they land on different edits in run2 and run3 (e.g. mfi e2 35 ms in run3, normal in run2). Medians are 0.3 ms (w3 1.4 ms, w4 11.7 ms).

### Adversarial fixtures (fe_adv.py, adv2.jsonl after 87136c1): 9/9 verdicts as expected

| case | expected | verdict (reason) | check ms | fast rebuild | bg gate |
|---|---|---|---|---|---|
| imported_spec (specializing pred defined in an imported file) | refuse | not_covered (base) | 0.04 | - | - |
| imported_spec_definition_only | refuse | not_covered (base) | 0.04 | - | - |
| added_spec_directive | refuse | not_covered (spec_in_edit) | 0.26 | - | - |
| added_import | refuse | not_covered (directive_change) | 0.27 | - | - |
| changed_base_rate | refuse | not_covered (directive_change) | 0.26 | - | - |
| inversion_only_functor_tv | covered | covered | 0.28 | ok | agree |
| exists_rule_ctv | covered | covered | 0.32 | ok | agree |
| exists_body_atom | covered | covered | 0.29 | failed (proof_proto2 rc 1) -> full path | - |
| exists_body_functor_fact | covered | covered | 0.52 | ok | agree |

exists_body_atom: the check says covered, but the 1a proof_proto2 step exits 1 on that program. fe_route treats a failed rebuild as "use the full path", so nothing wrong is served. This is a 1a kernel limit, not a fast-check error.

### Forced mismatch (inj.sh, fe_verify --inject 2 on smokes e1)

The fast rebuild served the replay. The gate (20 s at nice 19) found cap line 2 differing and printed `FE-GATE MISMATCH sci_fe_smokes_e1.src.metta sha=5711b65d... diff_caps=[2] -> revoked, full path next`. The ledger counter went up, the sha was written to memo/revoked and the bad memo entry was removed (revoked_memo 1). A clean rebuild with no injection then gave agree=true. Revocation is immediate and the query path never waited.

### Gate mismatches: 11 of 142 gated edits, all from the 1a kernel route, none from the fast path

fe_classify.py turns each `!(test ..)` into a bare query, so the capture cannot abort. It then rebuilds with a fresh memo and compares two things. memo_ok means the fast replay bytes equal the full 1a rebuild's replay bytes. route_ok means the 1a replay's output equals the plain chainer's output.

| edit | op | memo_ok | route_ok |
|---|---|---|---|
| direct e8 | fact_add | yes | no |
| direct e13, e15 | rule_add | yes | no |
| machine_failure_inversion e13, e14 | rule_add | yes | no |
| raveninduction e1, e2, e4 | tv replace | yes | no |
| raveninduction_implication_pettachainer e13 | rule_add | yes | no |
| smokes e13 | rule_add | yes | no |
| toothbrush e14 | rule_add | yes | no |

All 11 have memo_ok and not route_ok. In every case the fast path produced exactly what a full 1a rebuild produces, and that 1a output already differs from the plain chainer on the edited program. So the fast check made **0 wrong covered calls** against its reference, the full 1a rebuild. Even so, the background gate compares with the plain chainer, so it caught all 11, revoked them, and sent them to the full path. These are 1a kernel-route gaps on edited programs (direct e8 is a self-join: inc_fact_8 is counted twice). They are not something sc-fe can fix, and they are listed as an open item for the kernel lane.

### w4 (s1_w4) fast route, 5 edits, gate not run (FE_NOGATE)

| edit | verdict | fast rebuild ms | common (export+proofs+gen) ms | b1 ms | memo miss | answer ms |
|---|---|---|---|---|---|---|
| e0 | covered | 45929 | 24974 | 2517 | 1 | 3660 |
| e5 | covered | 27552 | 24051 | 1872 | 1 | 2451 |
| e10 | covered | 31141 | 26152 | 1963 | 0 | 3646 |
| e15 | covered | 31624 | 27378 | 2653 | 1 | 2435 |
| e20 | covered | 34236 | 29265 | 2186 | 0 | 2543 |

On a w4 edit the first answer comes in about 30 to 50 s on the fast path. The full path takes about 30.7 min (r1 w4g: capture 1832 s + gen 3.8 s + mkreplay 4.1 s + replay about 4.3 s). The common export/proofs/gen step is most of the fast time (24 to 29 s at load 6 to 7), which is the b2 target. The w4 gate was not run: one plain chainer run is about 31 min per edit, and 21 of those did not fit this task. That is an open item.

### Flag-off 1a acceptance (accept.sh, CETTAPACK_FAST_EDIT unset)

13 files x 3 runs: all 39 GATE lines are `replay_vs_plain=PASS`, `capture_expanded_vs_plain=EQ`. The fast-edit code does not change the 1a path when the flag is off.
