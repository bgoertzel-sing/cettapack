## Summary

The order asked whether, after a program edit that the fast-edit check (fe_check) calls covered, the router can answer the new version from the previous version's capture plus the edit, with no chainer run before the answer, while keeping P2E's guarantees (no replay HIT before the background verification says EQ, 0 wrong answers). Yes, for edits that only delete facts or rules. On the S2 edit sets, 58 of the 89 covered edits (65%) now skip the capture, and all 89 first answers equal the plain chainer run. On w4 (39919 forms), a covered deletion answers in a median of 26.6 s instead of 2091 s on P2E's capture path, about 80 times faster. No replay was served from a new version before its verification finished EQ. Suite and 1a acceptance pass at RUNS=3: all gates PASS, floor 1.00x, 57 of 91 ids served, 0 wrong. Flags off is byte-identical to main, and the joint tests pass.

There is one finding to note. Taking fe_check's covered verdict at face value (no guard) gave 6 wrong first answers out of 89: two TV edits and four added queries. The background check caught every one before any HIT, but each wrong answer was still printed once. So the default now has a guard: TV edits and added or changed queries go to P2E's cold path. Those 6 cases belong to the fe_check owner, and fe_check was not edited. Still open: the slowest step left on the w4 path is gen_lazy (about 7 s). I propose making it incremental per form but did not implement it, because it is well over the 2-hour bound (see item 6). The branch is committed locally. The push needs GitHub credentials this host does not have (the order says no push is needed).

## Details

Branch hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip, from cettapack main a4a538f. Code: bench/sc1/accept/accept_p2f.sh (opt-in P2F_EDIT=1), p2f_synth.py (guard P2F_GUARD, default deletes), p2f_lineage.py, p2f_edits.sh, p2f_edit_table.py, p2f_mm_summ.py. Design: docs/p2f-edit-capture-skip.md. Evidence: evidence/p2f-2026-12-07/ (README.md has commands, hashes, flags; tables/, runs/, acceptance/, identity/, flagsoff/, tests/, logs/, scripts/). P2F adds files only. No existing file changed, and fe_check (bench/sc-fe) was used only through `fe_check check` and fe_base.py.

### 1. First-answer time on covered edits, P2E cold path against P2F

First-answer time is measured from the key miss to the printed answer (the COLD line's cold_wall_ms), with one run per edit and per arm. Arms alternate order, and every run is serialised with flock.

Default configuration (guard on). Admitted edits are measured in sets1. The guard only adds a refusal, so the admitted path is the same code. Refused edits were rerun with the guard in sets2 and took P2E's cold path. Source: tables/guarded.md, built by scripts/guarded_table.py from tables/sets1.tsv and tables/sets2.tsv.

| set | covered | skip capture (guard) | P2E median | P2E worst | default (guarded) median | worst | median ratio | first answer == plain |
|---|---|---|---|---|---|---|---|---|
| base_rate_acceptance_game_pettachainer | 3 | 3 | 6436 | 6495 | 5760 | 6773 | 1.1x | 3/3 |
| deductionrevision | 2 | 2 | 2060 | 2491 | 1966 | 2438 | 1.0x | 2/2 |
| direct | 7 | 7 | 416 | 606 | 194 | 278 | 2.1x | 7/7 |
| existential_residual | 12 | 7 | 1368 | 1813 | 884 | 1584 | 1.5x | 12/12 |
| flyingraven | 2 | 2 | 3116 | 3591 | 2980 | 3592 | 1.0x | 2/2 |
| machine_failure_inversion | 14 | 7 | 922 | 1370 | 506 | 1370 | 1.8x | 14/14 |
| raveninduction | 6 | 4 | 2248 | 4380 | 198 | 4456 | 11.3x | 6/6 |
| raveninduction_implication_pettachainer | 3 | 3 | 726 | 760 | 237 | 327 | 3.1x | 3/3 |
| s0_w3_benchgen | 14 | 7 | 68336 | 82103 | 66189 | 85011 | 1.0x | 14/14 |
| smokes | 9 | 7 | 9514 | 22706 | 216 | 23211 | 44.0x | 9/9 |
| stationops_fold_inverse | 3 | 2 | 418 | 657 | 378 | 673 | 1.1x | 3/3 |
| toothbrush | 14 | 7 | 1218 | 1757 | 1188 | 1830 | 1.0x | 14/14 |

all: covered 89, skip the capture under the guard 58 (65%), first answer == plain 89/89
admitted classes: {'tv': 1, 'fact_rm': 32, 'rule_rm': 25} refused classes: {'tv': 21, 'query_add': 10}
checks: OK

Without the guard (fe_check trusted as is; tables/sets1.md): all 89 covered edits took the P2F path. The median ratios were direct 2.1x (416 to 194 ms), existential_residual 1.8x, machine_failure_inversion 2.1x, raveninduction 11.7x (2247 to 195 ms), raveninduction_implication 3.1x, smokes 44x (9514 to 216 ms), toothbrush 2.7x, s0_w3_benchgen 1.3x, and 1.0-1.1x on base_rate_acceptance_game, deductionrevision, flyingraven and stationops_fold_inverse. On those four programs the replay itself still runs most queries on the chainer, as P2E's warm path does for them, so skipping the capture saves little. CPU before the answer follows wall time (tables/sets1.md column "CPU before answer").

w4 (s1_w4, 39919 forms; tables/w4.md, tables/w4_raw.md). Each w4 chainer run takes about 20-35 minutes, so I measured a subset: one capture-path arm per stream, and two streams in parallel after the base. Timings are therefore somewhat inflated by load.
- Guarded (default), covered deletions e9, e10, e16, e17: P2E capture path (e9) 2091 s (capture 2069 s, foreground CPU 2087 s). P2F median 26.6 s, worst 30.1 s (foreground CPU about 26 s), 85x. All 4 skip the capture, and all 4 verify EQ.
- Unguarded (P2F_GUARD=none), tv e0, tv e1, query_add e19: P2E capture path (e0) 2038 s; P2F median 25.5 s, worst 30.2 s. All 3 verify EQ.

Not-covered edits are unchanged. They take P2E's cold path inside the P2F router. Across 10 sets and 65 edits, the per-set median of the per-edit ratio (P2F router / P2E router) is 0.95-1.06, and 65/65 answers equal plain (tables/sets1.md, second table).

Share of covered edits that skip the capture: 89 of 89 (100%) without the guard, and 58 of 89 (65%) with the default guard (32 fact_rm, 25 rule_rm and 1 TV edit with no TV-patched form). On w4, 4 of the 4 guarded covered deletions skip it.

Process accounting: the P2F answer path is key check, fe_check (1-16 ms), proof_proto2 + gen_lazy, p2f_synth, mk_replay, then one run of the new replay. The COLD lines show capture_ms=0, and the plain run is the nice-19 background verification (bg_cpu_ms is separate from fg_cpu_ms). Per-step medians are in the "P2F path steps" tables.

### 2. 0 wrong answers served; verification outcomes

- Default (guarded): first answer equal to plain in 89/89 S2 covered edits and 4/4 w4 edits; 65/65 not-covered edits. Every P2F-path verification ended EQ (58 S2 + 4 w4).
- Unguarded (sets1, raw fe_check trust): 83 EQ and 6 DIFF. The 6 DIFF cases are existential_residual e1 and e4 (TV edits: the chainer orders disjunction witnesses by TV and its last float digits differ from the patched line), and machine_failure_inversion e19 e20 and raveninduction e19 e20 (added queries: the kernel answers, the chainer finds nothing). In each case the printed first answer was wrong. The verification returned DIFF, and the replay and key were dropped with no HIT. These are covered verdicts that do not hold for the kernel route. I report them to the fe_check owner and made no change to fe_check. Because of them, the guard is on by default.
- HIT before EQ: 0 everywhere. The lookup right after every P2F answer (PENDINGPROBE) gave sigst=NOREPLAY with state PENDING in all sets1/sets2/w4 runs, with violation=no.

### 3. Forced mismatch (tables/mm.md, runs/mm/)

- mm_er (existential_residual e0, a covered TV edit; the test hook P2F_FORCE_MISMATCH makes p2f_synth keep the previous version's stale line for form 9): printed in 207 ms. The background verification returned DIFF, with VERIFY_MISMATCH logged, replay and key DROPPED, and KEEP. The probe right after the answer was NOREPLAY/PENDING. Both warm rounds were served by the chainer (KEEP, KEEP) and gates PASS. FINAL verify=MISMATCH.
- nat_er (existential_residual e1, the natural mismatch, no injection): the same outcome. DIFF, dropped, no HIT.
- mm_sm (smokes e9, the hook flips one digit in cap line 0): the injection did not change the printed answer, so verification was EQ. The later HITs passed replay-vs-plain in all 3 probes and the round. This injection did not test the drop path; mm_er does.
- ctl_sm (smokes e10, control): EQ. The probe right after the answer was NOREPLAY/PENDING, then HIT only after EQ, gates PASS.
- Fix after the run: the mm table's "injected" column showed "no" for all cases, because the FORCED_MISMATCH log line is cut at 200 characters. p2f_mm_summ.py now reads o/<name>.p2f.json. The runs were not repeated.

### 4. Suite and 1a acceptance (RUNS=3, P2F router with P2F_EDIT=1)

- Suite (acceptance/e2e_rep1.*): 40 files, gates PASS on 40/40 (all rounds). Floor 1.00x (lowest router x; kept files run the chainer). Routed files: 31, 2.35x sum of medians; all 40 files 1.93x. Ids served natively: 57 of 91 kernel-exact. Served ids that are not kernel-exact: 0. e2e_forward_incremental_base_rates exits 1 on both plain and replay, as in P2E.
- 1a (acceptance/acc_chain.log, acc.*): 13 programs, gates PASS 13/13 (39/39 rounds), floor 1.00x, sum 3.12x. FB gate PASS 11/11, TV equality OK, proof match with 0 misses.

### 5. Flags off identity, joint tests, note-derived content

- Router with P2F_EDIT unset against accept_p2e.sh, on 4 1a programs (flagsoff/, scripts/flagsoff.sh, flagsoff_cmp.sh). Every file the runs leave is byte-identical (replay, route, skel, load, closedq/openq/writeq logs), as is the printed cold output, once the run directory prefix is normalized. The chain's first summary said "0 same" for two reasons. Each run has its own ccache directory, and the skel's (pln-load-args) line contains that absolute path. The 2 differing lines per program are those paths, and the hash directory name is the same. After normalizing: 4/4 SAME (flagsoff/flagsoff_cmp.log). The COLD line's non-timing fields are equal. accept_p2f.sh only appends its own p2f fields (p2f=no p2f_why=off ...). accept_p2e.sh itself is unchanged.
- Generator identity: this tree at default flags against main a4a538f (git archive), gen_lazy + mk_replay on P2C's final captures (identity/genid2_*, scripts/genid2_run.sh, p2f_gen_identity.sh). Suite: 56 of 58 SAME. In the other 2, only a traceback's file path differs (the same line numbers), and they fail the same way on both sides as in P2E: test_backward_open_query_results (export timeout) and test_forward_incremental_base_rates (truncated capture). 1a: 13 of 13 SAME. The chain's first run (identity/genid_run.log, "0 SAME") was wrong for two reasons. It compared against CETTAPACK_P2D=0, which main no longer equals because P2D was merged with default on. Its summary also counted lines containing " SAME", although those lines list differing file names. It still serves as a negative control: the comparison does detect a change. A first rerun was also invalid, because the scratch copy of the script resolved the tree relative to itself (identity/genid2_run.badroot.log). The numbers above come from the corrected run.
- Joint tests: kernel/joint unittest 44 OK, kernel/joint_bounds unittest 9 OK (tests/).
- No note-derived content: the diff is code, scripts, a design doc, timing logs, counts, ids and public fixture statements.

### 6. Slowest remaining step and its replacement

On the small S2 programs, the remaining time is the replay run, which is the answer itself. On w4 the first answer (about 22-30 s) is split across gen_lazy (5.4-9.0 s), p2f_synth (4.1-6.1 s), the replay run (2.8-4.6 s), the key check's C export (3.0-4.5 s) and mk_replay (2.6-3.4 s). The slowest step is gen_lazy, which regenerates the lazy program for all 39919 forms when a deletion touches a few. The replacement I propose has two parts. First, a per-form memo of gen_lazy's output, keyed by the form's tokens and its export ids, that regenerates only touched forms. Second, p2f_synth should take the changed-form list from fe_check's diff instead of re-tokenizing every form. I did not implement this. gen_lazy carries cross-form state (P2D deferred compileadds, query instrumentation, query tables), so an incremental version needs its own identity check on every suite program and a w4 re-measurement that costs about 20 minutes of verification per edit. That is well over the order's 2-hour bound. Details are in docs/p2f-edit-capture-skip.md section 4.

### Limits

- The guarded admitted rows come from sets1, which ran before the guard commit (7ced786 → e6e3f97). The guard only adds refusals. The 31 refused edits were rerun with the guard (sets2, plus sets2b for stationops_fold_inverse e0, which the chain's sets2 list missed).
- Provenance of sets1: the run logs record head=7ced786 (dirty=1 from 04:11 UTC on: p2f_edit_table.py, the untimed table script, was being edited). direct's base run started 6 s before the 7ced786 commit (head=a4a538f with the P2F files still untracked). Between 7ced786 and e6e3f97 the runtime files accept_p2f.sh, p2f_lineage.py and p2f_edits.sh are unchanged, and p2f_synth.py only gains the 13 guard lines.
- w4 is a subset: 4 guarded and 3 unguarded edits, 2 capture-path samples, and two parallel streams, so the absolute times are inflated by load.
- Each covered edit had one run per arm, so the ratios for small programs carry run-to-run noise of about 10%.
- fe_check now calls 10 S2 edits covered that v2's verdicts_r2.tsv calls not covered (base_rate_acceptance_game, deductionrevision, flyingraven, stationops). All 10 answered correctly.
- Not pushed: git fetch --prune origin ok, origin/main (a4a538f) is an ancestor of HEAD; git push -u origin hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip failed with "could not read Username for 'https://github.com'" (this host has no GitHub credentials). The order says no push is needed; the branch is committed locally in wt/p2f.
