# sc-fe: fast edit-coverage check, edited KBs route at once, verified in the background

Task t-2026-12-05-cettapack-sc-fast-edit-check. Branch hive/t-2026-12-05-cettapack-sc-fast-edit-check (local only, no push).

## Summary

@@SUMMARY@@

## What was built (all under bench/sc-fe, plus one guarded change in bench/s1/kernel/export_kb3.py)

| file | role |
|---|---|
| fe_check.c | the fast coverage check (C). `record PROG DIR` stores the base forms; `check DIR EDITED` diffs forms by common prefix/suffix and answers `covered` or `not_covered reason=...` with its own ms. Refuses on: base flags not `ok 1`, a changed dependency (deps.txt: sha256 + size + mtime_ns; stat tuple equal = no rehash), any directive change (import, set-base-rate, priors, logic config, anything that is not a compileadd or a query), a specializing-predicate mention in the edit, an edited functor that is not mapped (the b2 functor relevance map), a variable/opaque KB name. |
| fe_base.py | base side, run once per base program: flags.txt (`ok 1`, or `ok 0 REASON`) and deps.txt. C1 guard: scans the whole import closure; any specializing-predicate mention in a non-image file refuses, definitions included; in image files a directive or a definition head counts. The image's examples/, tests/ and benchmarks/ count as user files. |
| fe_rebuild.py | fast rebuild of a covered edit: export_kb3, proof_proto2, gen_lazy, then (b1) one cap line per static compileadd from the per-form memo (key = sha256(chainer image id, preamble id, form text), files written by atomic rename; a miss is compiled alone, preamble plus that one form), then mk_replay. |
| fe_verify.py | background whole-file gate: chainer at nice 19, one at a time (flock), full replay compared byte for byte with the fast replay. If the capture aborts (the program's own `!(test ..)` fails after an edit, so the chainer prints no cap lines), it compares the plain program's chainer output with the fast replay's output instead. Mismatch: the program sha goes to MEMO/revoked, the memo entries of the differing cap lines are deleted at once, a loud `FE-GATE MISMATCH` line goes to stderr, and the ledger gets a line with `fe_gate_mismatch_total=N`. `--inject J` corrupts cap line J (forced-mismatch test). |
| fe_route.py | the opt-in entry point. Unless `CETTAPACK_FAST_EDIT=1` it prints `FE off`, exits 3 and reads or writes nothing. On: revoked, so full path; not covered, so full path; rebuild failed, so full path; otherwise `FE fast <replay>`, with fe_verify started detached at nice 19. The query path never waits for the gate. |
| fe_edits.py, fe_gate_all.py, fe_adv.py, fe_classify.py, fe_summ.py | the test drivers: verdicts for the 264 edit scripts, fast route + first answer + gate per covered edit, adversarial fixtures, mismatch classification, tables. |
| export_kb3.py (guarded) | with `CETTAPACK_FE_SNAP=1` (set only by fe_rebuild), test- and collapse-wrapped queries also get their own `<kb>@qN` KB snapshot, as bare queries already did. Unset gives the 1a behaviour, byte for byte (checked: dag, map and exit code identical on all 391 example files in the image, old vs new export_kb3). |

## Decisions the order left open

- **b2 (dag segment reuse) not built.** b1 plus a full re-export already gives a w3 fast rebuild of about 1.4 s median (export, proofs and gen_lazy are about 0.5 to 1 s of that, the memo about 0.15 s). b2 could save at most the export part. On w4, export plus proofs take about 14 s, so b2 is the next step if w4 edits ever need a fast answer under about 15 s. It is not needed for the w3 target.
- **Gate reference when the capture aborts.** Many edits change a value that the program's own `!(test ..)` checks. The whole-file capture then stops with rc 1 and prints no cap lines, so there is no full replay to compare. In that case the gate uses the 1a router rule (acceptance 7): the plain edited program, run by the chainer, must print exactly what the fast replay prints, with the same rc.
- **Revocation on an aborted capture.** It deletes every memo entry the program used, not only the differing ones, because there are no gate cap lines to diff against. This costs memo misses on later rebuilds and is never wrong.
- **Test/collapse query snapshots (CETTAPACK_FE_SNAP).** The 1a export keys `!(test (query ..))` and collapse queries by the bare KB name. Two such queries on one KB then share proof keys in the replay, so after an edit one query picked up the other's proofs (direct e6). The fast path sets the flag, so each query gets its own `@qN` snapshot, as bare queries already do. The 1a path is unchanged. The same latent issue exists in 1a: base files are only safe because the per-file acceptance compares every routed file with plain.

## Forced-mismatch (revoke) test

smokes e1, `fe_verify.py --inject 2` (cap line 2 of the fast replay and its memo entry corrupted): the gate reported a mismatch with diff_caps=[2], printed `FE-GATE MISMATCH sci_fe_smokes_e1.src.metta sha=5711b65d68863805 diff_caps=[2] -> revoked, full path next`, and the ledger reached `fe_gate_mismatch_total=1`. The corrupted memo entry was deleted. The next fe_rebuild recompiled it (memo_miss 1) and the gate agreed again. With the program still listed in `revoked`, `fe_route.py` answers `FE full revoked`.

## Results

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

## Adversarial fixtures (fe_adv.py, base and edit written into the image examples dir)

| case | expected | verdict | reason | check ms | fast rebuild | gate |
|---|---|---|---|---|---|---|
| imported_spec | not_covered | not_covered | base flags: spec:sci fxa speclib.metta: !(set-specializing-predicat | 0.04 | - | - |
| imported_spec_definition_only | not_covered | not_covered | base flags: spec:sci fxa specdef.metta: (= (fxa-helper $p) (set-spe | 0.04 | - | - |
| added_spec_directive | not_covered | not_covered | spec_in_edit | 0.264 | - | - |
| added_import | not_covered | not_covered | directive_change | 0.265 | - | - |
| changed_base_rate | not_covered | not_covered | directive_change | 0.263 | - | - |
| inversion_only_functor_tv | covered | covered | ok | 0.276 | ok | agree (answer_lines) |
| exists_rule_ctv | covered | covered | ok | 0.322 | ok | agree (replay_bytes) |
| exists_body_atom | covered | covered | ok | 0.285 | export refused -> full path | - |
| exists_body_functor_fact | covered | covered | ok | 0.521 | ok | agree (replay_bytes) |

All 9 verdicts as expected. The only adversarial edit whose fast rebuild failed (an atom added inside an Exists body) is refused by the exporter and goes to the full path; it is never answered fast.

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

### Gate mismatches: 9, all from the 1a kernel route, none from the fast path

fe_classify.py turns each `!(test ..)` into a bare query, so the capture cannot abort. It then rebuilds with a fresh memo and compares two things. memo_ok means the fast replay bytes equal the full 1a rebuild's replay bytes. route_ok means the 1a replay's output equals the plain chainer's output.

| edit | op | memo_ok | route_ok |
|---|---|---|---|
| direct e8 | fact_add | yes | no |
| direct e13, e15 | rule_add | yes | no |
| machine_failure_inversion e13, e14 | rule_add | yes | no |
| raveninduction e1, e2, e4 | tv replace | yes | no |
| raveninduction_implication_pettachainer e13 | rule_add | yes | no |

All 9 have memo_ok and not route_ok. In every case the fast path produced exactly what a full 1a rebuild produces, and that 1a output already differs from the plain chainer on the edited program. So the fast check made **0 wrong covered calls** against its reference, the full 1a rebuild. Even so, the background gate compares with the plain chainer, so it caught all 9, revoked them, and sent them to the full path. These are 1a kernel-route gaps on edited programs (direct e8 is a self-join: inc_fact_8 is counted twice). They are not something sc-fe can fix, and they are listed as an open item for the kernel lane.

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
