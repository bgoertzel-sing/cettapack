# t-2026-12-07-cettapack-sc-p2g-edit-fixes: result

worker.protocosmopopos, 2026-12-07

## Summary

The order asked for the three fixes P2F's review required before its edit path can be the default, plus an incremental gen_lazy. All four are done and committed (branch hive/t-2026-12-07-cettapack-sc-p2g-edit-fixes). (1) The P2F path now writes the new version's capexp.out, so a P2F-served version keeps routing: mm_sm is routed with a HIT in all 3 rounds and capexp EQ in every round (P2F: KEEP after round 1). (2) After the background verification is EQ, the version's full capture, rebuilt at nice 19 beside it, provides the replay that put stores and the next version's lineage capture. On w3 the replay served after a covered edit is now 0.98-1.77x the capture-built one (it is the same file, byte for byte, in 5/5 versions) instead of 155-171x with P2F's behaviour, where the loss of writer lines was inherited from version 2 on. (3) On 33 rule-generated covered deletions that keep the program working (existential_residual 10, base_rate 14, w3 5, w4 3, stationops 1, each a lineage of successive edits), every first answer matched the plain run, no HIT came before the verification, and the gen_lazy identity held on every version. The first answer is 84x faster on w4 (21.9 s against 1830 s), 1.1x and 1.2x (medians) on w3 and existential_residual, and about 1.0x on base_rate, which runs entirely on the chainer. Covered edits that break the program's own test are in a separate table (smokes 44-50x there, for example; most others 1.0-1.9x). (4) gen_lazy_inc.py makes gen_lazy incremental per form: byte-identical output on 57/58 suite and 13/13 1a programs (the 58th fails the same way in both, as before) and on every lineage version including w4; the w4 gen step goes from 5.8 s to 0.3 s in the router, and the w4 first answer from 22.1 s to 16.7 s.

Two things came out of the measurement that you should know about. First, successive deletions exposed a case P2F's guard did not cover: on existential_residual, after 6 deletions, P2F printed a wrong first answer twice (caught by the verification, no HIT). The carried "serve natively" decision cited the deleted fact. P2G now keeps such a query on the chainer inside the answer replay (P2G_DEPDROP). It is a heuristic, and the verification remains the guarantee. Second, the acceptance holds: suite RUNS=3 has 40/40 gates PASS, floor 1.00x, 55 of 91 served and 0 served outside the kernel-exact set (the first suite run had 53/91 because I let a w4 run overlap it, so I reran it alone). 1a passes 13/13, flags off is byte-identical to main (5/5), and the joint tests pass. Still open: most suite programs have no covered deletion that keeps their own test passing (direct, smokes, toothbrush and five others: 0), so the working set rests on 5 programs. The smokes control is a broken-program edit; its capexp is now EQ in every round, but P2E's cost gate keeps it on the chainer. Its deleted fact is cited by the query, so P2G_DEPDROP runs that query on the chainer, and a failing program's capture cannot be rebuilt. With P2G_DEPDROP=0 the same edit is routed with a HIT in every round. mm_sm is routed in every round under the defaults. The branch is not pushed: this host has no GitHub credentials, and the order says no push is needed.

## Details

Branch hive/t-2026-12-07-cettapack-sc-p2g-edit-fixes from cettapack main ec282a1 (P2F merged, PR #35), code head cc9b650 (the report and evidence are in the commit after it; see git log). Evidence: evidence/p2g-2026-12-07/ (README.md: commands, hashes, flags; tables/, chains/, logs/, identity/, acceptance/, flagsoff/, tests/, scripts/). Design: docs/p2g-edit-fixes.md. One existing file changes: bench/sc1/accept/accept_p2f.sh, and every change there is inside a P2F_EDIT=1 branch. p2f_synth.py and p2f_mm_summ.py are P2F files that run only with P2F_EDIT=1 or in the tables. gen_lazy.py, mk_replay.py, p2d_state.py, accept_p2e.sh and bench/sc-fe (fe_check, used only through 'fe_check check' and fe_base.py) are unchanged.

### Item 1: capexp.out on the P2F path (review finding 3)

The P2F path now removes the previous version's o/NAME.capexp.out and writes this version's (the printed answer; replaced by the rebuilt capture's expansion when the rebuild succeeds). Forced-mismatch and control runs, 3 warm rounds each, P2G router (evidence mm/, mm2/, mm3/; tables/mm*.md):

| run | case | printed | verification | lookup right after the answer | probation / rounds: replay arm served by | gates | capexp vs plain per round | final |
|---|---|---|---|---|---|---|---|---|
| P2F (evidence/p2f-2026-12-07) | mm_sm, smokes e9 | 215 ms | EQ | NOREPLAY | probes HIT x3; rounds HIT, KEEP | PASS | DIFF, DIFF | chainer (KEEP after r1: capexp=DIFF) |
| P2F | ctl_sm, smokes e10 | 215 ms | EQ | NOREPLAY | probes HIT x3; rounds HIT, KEEP | PASS | DIFF, DIFF | chainer (KEEP after r1: capexp=DIFF) |
| P2G mm2 (final code) | mm_sm, smokes e9 | 227 ms | EQ | NOREPLAY | probes HIT x3; rounds HIT, HIT, HIT | PASS x3 | EQ, EQ, EQ | **routed** |
| P2G mm2 | ctl_sm, smokes e10 | 12369 ms | EQ | NOREPLAY | probes HIT x4; then KEEP by the cost gate | PASS x3 | EQ, EQ, EQ | chainer (cost gate) |
| P2G mm3 | ctl_sm with P2G_DEPDROP=0 | 232 ms | EQ | NOREPLAY | probes HIT x3; rounds HIT, HIT, HIT | PASS x3 | EQ, EQ, EQ | **routed** |
| P2G mm | mm_er / nat_er (guard none, forced / natural mismatch) | 518 / 1399 ms | DIFF, dropped | NOREPLAY | KEEP x3 | PASS x3 | DIFF (stale file of a dropped version) | chainer |

The capexp gate no longer kicks a P2F-served version back: mm_sm is routed with a HIT in every round. The smokes control e10 is a broken-program edit (the deletion makes smokes' own test fail). Its deleted fact is cited in the query's previous answer, so P2G_DEPDROP (item 3) keeps that query on the chainer inside the answer replay, which is why its first answer is 12.4 s. The rebuild cannot replace that replay (the failing program's capture is truncated, and mk_replay rejects it), so the replay is no faster than the chainer and P2E's cost gate keeps the program on the chainer after probation. That is the cost gate working as designed, not the capexp defect: capexp is EQ in all three rounds. mm3 shows the same edit with P2G_DEPDROP=0 (P2F's carry).

### Item 2: full capture rebuilt in the background (review finding 2)

When P2G_REBUILD=1 (the default with P2F_EDIT=1), the version's own capture program runs at nice 19 right after the P2F answer is printed, beside the plain verification run. After the verification is EQ, vcommit takes that capture if it exited as the plain run did and its expansion equals the plain output byte for byte. mk_replay then rebuilds the replay from it with all capw writer lines, put stores that replay (PUTREPLAY src=rebuild), and the full capture becomes the next version's lineage capture. The answer path is unchanged and runs no capture. The verification stays an independent plain run: replacing it by the capture would compare the printed answer against an instrumented run. So the rebuild costs one more chainer run of background CPU per covered edit, and the first HIT waits for max(plain, capture) instead of the plain run (w4: about 1780 s instead of about 1500 s).

Results on the 33 working lineage versions: rebuild ok 33/33, and put stored the rebuilt replay 33/33. Where P2E's capture-built replay was measured (31 versions), the put replay equals it byte for byte once each run's state directory is normalized in 31/31. On w4 the synthesized replay was already identical (sha equal 3/3).

w3, the same rule-generated lineage with P2G against P2G_REBUILD=0 (P2F's behaviour). Source: tables/w3_rebuild.md, chains_rb0/.

| v | deleted form | P2E first ms | P2G first ms | rebuild=0 first ms | P2G synth w_dropped/w_none | rebuild=0 synth w_dropped/w_none | warm P2E capture replay ms | warm P2G put ms | warm rebuild=0 put ms | P2G put / P2E | rebuild=0 put / P2E |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 1935 | 97445 | 79993 | 72428 | 2/0 | 2/0 | 371 | 510 | 63310 | 1.37 | 170.65 |
| v2 | 2043 | 79122 | 72384 | 79800 | 2/0 | 0/2 | 341 | 335 | 57686 | 0.98 | 169.17 |
| v3 | 2310 | 77877 | 75310 | 61947 | 2/0 | 0/2 | 343 | 355 | 53002 | 1.03 | 154.52 |
| v4 | 612 | 79279 | 80208 | 63857 | 2/0 | 0/2 | 317 | 345 | 52538 | 1.09 | 165.74 |
| v5 | 415 | 81137 | 76330 | - | 2/0 | - | 328 | 580 | - | 1.77 | - |

With rebuild off, the writer lines dropped at version 1 are missing from the stored capture from version 2 on (w_none=2: the inherited loss), and the replay served after EQ is 155-171x slower than the capture-built one, because two queries run on the chainer inside it. With rebuild on, every later version starts from a full capture. Its own edit still drops 2 writer lines in the answer replay (the forms before those queries changed), but the replay served after EQ is the capture-built one: 0.98-1.77x (acceptance 2: within 2x; it is the same file as P2E's, so the spread is run-to-run noise on a loaded host). The first answer on w3 stays about 1.0-1.2x P2E's: the answer replay keeps the two edited-prefix writer queries on the chainer, and that cannot be avoided without running them. The replay served after the verification runs them natively, which is the review's requirement.

### Item 3: rule-generated covered edits that keep the program working (review finding 1)

Rule (bench/sc1/accept/p2g_editgen.py, p2g_chain.sh): the candidates for program W are the single deletions of a fact or rule form, in a seeded shuffle (seed = int(sha256("p2g:"+W)[:8], 16)). Version k of the lineage is version k-1 minus the next candidate that fe_check calls covered against version k-1's lineage record and whose plain run exits 0 (a failing !(test ..) exits 1). For w4 the plain run is not pre-checked (about 20 min each); w4 versions are classified from the verification's plain run (rc 0) and the capture's rc (0). Only deletions are used: under P2F's default guard any other covered edit takes P2E's cold path. Each version runs two arms, alternating order: p2e (accept_p2e.sh on a copy of the state) and p2g (accept_p2f.sh P2F_EDIT=1, answered from version k-1's stored capture), followed by probation and 3 warm rounds (cold path only on w4). The replay a HIT would serve is then timed 3 times per arm.

How many working deletions exist (survey/, single deletions from the original): base_rate 57 of 78, existential_residual 10/10, stationops 1/7, and 0 for direct (7), smokes (10), toothbrush (11+), machine_failure_inversion (10), raveninduction (4), raveninduction_implication (4), deductionrevision (8) and flyingraven (6). s0_w2_wmtm is chainer-only (no P2F path). So the working set covers 5 programs. stationops has only 1 working deletion, so it has no 3-edit lineage. The other four have 3, 5, 10 and 14 successive versions.

Per program (working covered edits only; tables/edits.md has every version):

| program | versions | P2F-served | P2E first median ms | P2G first median ms | median ratio | warm put/P2E median | worst put/P2E | routing after EQ (rounds measured) | first==plain |
|---|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 14 | 14 | 7576 | 8040 | 1.0x | 1.05 | 1.27 | 0 routed (HIT in every round), 0 kept by the cost gate, 14 no native answer possible | 14/14 |
| existential_residual | 10 | 10 | 485 | 314 | 1.2x | 0.95 | 1.12 | 5 routed (HIT in every round), 2 kept by the cost gate, 3 no native answer possible | 10/10 |
| s0_w3_benchgen | 5 | 5 | 79279 | 76330 | 1.1x | 1.09 | 1.77 | 5 routed (HIT in every round), 0 kept by the cost gate, 0 no native answer possible | 5/5 |
| s1_w4 | 3 | 3 | 1828707 | 21858 | 83.7x | 1.35 | 1.35 | cold path only (w4: no warm rounds) | 3/3 |
| stationops_fold_inverse | 1 | 1 | 1155 | 1224 | 0.9x | 0.75 | 0.75 | 0 routed (HIT in every round), 0 kept by the cost gate, 1 no native answer possible | 1/1 |

all: 33 working covered edits, all P2F-served (fe_check covered, guard admitted, no fallback); first answer equal to the plain run 33/33 (verification EQ); 0 HIT before EQ (no VIOLATION line; the lookup right after every answer returned NOREPLAY 33/33); every served replay round passed replay == plain; rebuild ok 33/33; gen_lazy_inc identity SAME 33/33 (the router's untimed check after the answer). The checks are in p2g_table.py, which fails if any of them fails ("checks: OK").

Notes on the numbers. The small-program arms ran while the w4 lineage was running in parallel on its own image (load 5-6 on 8 cores), so per-version ratios on base_rate swing 0.6-1.4x around 1.0; base_rate runs entirely on the chainer ("no native answer possible": its queries sit inside a definition), so 1.0x is the expected value there. existential_residual: 1.0-2.0x per version, 1.2x median. In 5 of its 10 versions P2G_DEPDROP kept 1-3 of its 5 queries on the chainer in the answer replay, which costs part of P2F's gain.

The P2G_DEPDROP finding. The first existential_residual lineage (chains_pre_depdrop/, before 5a62703) had P2F's carry only. At v6 and v7 it printed a wrong first answer: a line was missing, "(: (by exposeKnownWitnesses cpu) (KnownWitnessDisjunction fido) (STV 0.0 0.9998...))". The verification returned DIFF, the replay and key were dropped, and no HIT occurred. These were pure covered deletions that the guard admits. The carried capqc line of that query cited the deleted fact (fidoRarelyChasesMilo) in both the kernel's and the chainer's answers. After the deletion the chainer derived a new zero-witness disjunction and the kernel did not. P2G_DEPDROP now drops a carried capq/capqc line whose answers name a deleted form (atom or compound proof name, matched as a whole token sequence; an atom-only first version matched the "(" of compound names and dropped every query on w3, fixed in bd6c4d4, chains_aborted/). mk_replay then keeps that query on the chainer inside the answer replay. With it, the same lineage ran 10/10 EQ. This is a heuristic: a dependence that leaves no name in the previous answers is not detected, and the verification remains the guarantee. fe_check called these deletions covered. Its relevance closure for (KnownWitnessDisjunction fido) is {KnownWitnessDisjunction} and does not reach Chases through the KnownExistential premise. This is a finding for the fe_check owner; fe_check was not edited.

Broken-program edits (covered by fe_check, but the deletion makes the program's own test fail; the first two per program in rule order, each from the base, cold path only). These are not speedups on working programs:

| program | deleted form | plain rc | P2E capture rc | P2E state | P2E first ms | P2G path | P2G first ms | ratio | P2G state |
|---|---|---|---|---|---|---|---|---|---|
| stationops_fold_inverse | 3 fact | 1 | 1 | REFUSED | 341 | P2F | 318 | 1.1x | EQ |
| stationops_fold_inverse | 9 rule | 1 | 1 | REFUSED | 393 | P2F | 380 | 1.0x | EQ |
| direct | 3 rule | 1 | 1 | REFUSED | 588 | P2F | 305 | 1.9x | EQ |
| direct | 4 fact | 1 | 1 | REFUSED | 430 | P2F | 394 | 1.1x | EQ |
| smokes | 3 fact | 1 | 1 | REFUSED | 10361 | P2F | 235 | 44.1x | EQ |
| smokes | 5 fact | 1 | 1 | REFUSED | 11640 | P2F | 233 | 50.0x | EQ |
| toothbrush | 19 rule | 1 | 1 | REFUSED | 679 | P2F | 510 | 1.3x | EQ |
| toothbrush | 23 fact | 1 | 1 | REFUSED | 834 | P2F | 715 | 1.2x | EQ |
| machine_failure_inversion | 12 rule | 1 | 1 | REFUSED | 717 | P2F | 592 | 1.2x | EQ |
| machine_failure_inversion | 3 fact | 1 | 1 | REFUSED | 359 | P2F | 344 | 1.0x | EQ |
| raveninduction | 4 fact | 1 | 1 | REFUSED | 2023 | P2F | 1792 | 1.1x | EQ |
| raveninduction | 5 fact | 1 | 1 | REFUSED | 2060 | P2F | 1847 | 1.1x | EQ |
| raveninduction_implication_pettachainer | 7 rule | 1 | 1 | REFUSED | 753 | P2F | 705 | 1.1x | EQ |
| raveninduction_implication_pettachainer | 8 rule | 1 | 1 | REFUSED | 755 | P2F | 722 | 1.0x | EQ |
| deductionrevision | 1 fact | 1 | 1 | REFUSED | 1668 | P2F | 1602 | 1.0x | EQ |
| deductionrevision | 3 fact | 1 | 1 | REFUSED | 1497 | P2F | 1475 | 1.0x | EQ |
| flyingraven | 1 fact | 1 | 1 | REFUSED | 522 | P2F | 750 | 0.7x | EQ |
| flyingraven | 3 rule | 1 | 1 | REFUSED | 3941 | P2F | 3554 | 1.1x | EQ |

### Item 4: gen_lazy incremental per form

Profile (cProfile, w4, 39919 forms): gen_lazy.py spends 4.6 s in five whole-file passes of its form splitter and 2.4 s in p2d_state's call graph over the program text; the per-form output generation is about 0.4 s. gen_lazy_inc.py memoizes the form split (previous version's spans; common prefix and suffix found by binary search; the middle re-split until the scan reaches a previous form's start inside the common suffix) and each definition form's call-graph contribution, and runs gen_lazy.py's own code for everything else (AST rewrite binds the memoized splitter in place of its tops), so export-dependent outputs are regenerated each time. The memo key covers the source of gen_lazy.py, p2d_state.py and itself.

Identity (byte for byte, every output file plus gen_lazy's log lines, run prefix normalized; identity/):
- suite (58 programs) x 3 ways (no memo; memo from the program with its middle form deleted, then the original; the reverse) + negative control: 57/58 SAME, negative control detected 57/57. test_backward_open_query_results: no comparison possible, the full gen_lazy.py fails on its inputs as in P2E/P2F (export timeout; only the traceback path differs).
- 1a (13 programs) x 3 ways + negative control: 13/13 SAME.
- In the production path (router, P2G_GENINC_CHECK=1, full gen_lazy.py after the answer): every P2G lineage version (37: 30 small/w3, 3 w4, 4 w3 with rebuild off) SAME, suite 40/40 SAME, 1a 12/12 SAME, 0 DIFF.

w4 timing: standalone (quiet host) gen_lazy.py 4.97 s, gen_lazy_inc.py with the previous version's memo 0.33 s (0.95 s without a memo). In the router on w4 lineage versions the gen step took 0.32-0.54 s (P2E arm's full gen_lazy: 6.5 s). w4 first answer with gen_lazy against gen_lazy_inc on the same version (v1 text, from the lineage base state, cold path, P2G_REBUILD=0):

| run | arm | gen ms | p2f_synth ms | answer replay ms | key miss ms | mk_replay ms | first answer ms | verification |
|---|---|---|---|---|---|---|---|---|
| w4_geninc2 (sequential, quiet host) | gen_lazy.py | 5819 | 4239 | 2970 | 3116 | 2553 | **22144** | EQ |
| w4_geninc2 | gen_lazy_inc.py | 315 | 4173 | 3077 | 3130 | 2488 | **16693** | EQ |
| w4_geninc (concurrent arms, loaded host) | gen_lazy.py | 10729 | 7243 | 5035 | 5281 | 3402 | 36768 | EQ |
| w4_geninc | gen_lazy_inc.py | 1061 | 8951 | 6052 | 5990 | 4175 | 32197 | EQ |

On a quiet host, the w4 first answer goes from 22.1 s to 16.7 s (1.33x). The difference is the gen step (5.8 s to 0.3 s), and the other steps are unchanged. In P2F's report, gen_lazy was 5.4-9.0 s of a 22-30 s first answer. The remaining answer path is p2f_synth (4.2 s), the key check's C export (3.1 s), the answer replay (3.0 s) and mk_replay (2.5 s), and these are now the next steps to make incremental.

### Suite and 1a acceptance, flags off, joint tests

- Suite, RUNS=3, P2F router with P2F_EDIT=1 and the P2G defaults (acceptance/e2e_rep2.*, head cc9b650, quiet host): 40 files, gates PASS on 40/40 in every round, floor 1.00x (lowest router x: kept files run the chainer), 1.94x sum of medians over all 40 files, 2.55x over the 30 routed files. Kernel-exact ids served natively: 55 of 91. Served ids outside the kernel-exact set: 0. No VIOLATION line. gen_lazy_inc identity SAME 40/40 in the production path. An earlier run (acceptance/e2e_rep1.*, head 4b7eed6) had the same gates and 0 wrong, but 53/91 served and 28 routed files: it overlapped my concurrent w4 gen_lazy pair (two w4 verifications), and borderline files (0.96-1.05x) were kept by the cost gate. That was my scheduling error, so I reran it alone; both runs are in the evidence.
- 1a, RUNS=3 (acceptance/acc.*, head 4b7eed6; the later commits change only P2F-path code that 1a does not reach): 13 programs, gates PASS 13/13 (39/39 rounds), floor 1.00x, 3.10x sum of medians; FB gate PASS 11/11; TV-EQ 1/1; proof match, 0 miss; gen_lazy_inc identity SAME 12/12 (s0_w2_wmtm is chainer-only).
- Flags off: this tree's accept_p2f.sh with P2F_EDIT unset against main ec282a1's (git archive), cold path, 5 programs (direct, smokes, machine_failure_inversion, toothbrush, existential_residual). Every file the run leaves in examples/ matches, as do the printed output, the COLD line's non-timing fields and the non-timing log; there is no P2G output and no lineage. Result 5/5 SAME at 4b7eed6 (flagsoff/flagsoff.log) and again 5/5 SAME at cc9b650 (flagsoff2.log).
- Joint tests: kernel/joint unittest OK, kernel/joint_bounds unittest OK (tests/).
- No note-derived content: the diff is code, scripts, a design doc, logs, counts, ids and hashes. The evidence holds no .metta files, no program text and no printed outputs (only their sha256).

### Limits

- The working edit set is 33 versions over 5 programs. The suite programs with tests have no covered deletion that keeps their test passing, apart from base_rate and stationops (1). So the speedup claims for working programs rest on existential_residual, w3, w4 and base_rate, and the last runs entirely on the chainer.
- w4: 3 versions, with a P2E arm on v1 only (1829 s; P2F measured 2091 s and 2038 s for P2E on other versions). The w4 lineage ran in parallel with the small-program chains, so absolute times are load-inflated.
- First answers are one run per arm per version. The warm replay figure is the median of 3.
- P2G_DEPDROP is a heuristic (above); the verification is the guarantee, as in P2F.
- The rebuild doubles the background chainer CPU per covered edit and delays the first HIT to max(plain, capture).
- Not pushed: git fetch --prune origin is ok. origin/main has moved to dae00e2 (PR #36, sc-fe-followups, bench/sc-fe only, including fe_check.c), so it is no longer an ancestor of this branch. The branch changes no bench/sc-fe file, and a merge has no conflicting paths (git merge-tree: 0 changed in both). All measurements used the fe_check built from ec282a1's source. git push -u origin hive/t-2026-12-07-cettapack-sc-p2g-edit-fixes failed with "could not read Username for 'https://github.com'" (no GitHub credentials on this host); the order says no push is needed, and the branch is committed locally in wt/p2g.
