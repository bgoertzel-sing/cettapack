# P2F resume instructions (for a resumed worker; read scratch/p2f-worker-prompt.md first: it is the full brief)

State at hand-off (2026-12-07 ~04:30 UTC by `date -u` on pop-os): the first worker ended its session because the remaining
work is ~4.5 h of detached runs that it could not wait out inside one session. Nothing is posted to the hive yet except
progress reports. Code: wt/p2f (branch hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip). Commits so far: 7ced786
(router + synth + lineage + harness + table); watcher.sh adds one more commit (guard) when sets1 ends.

## What is running (detached, nothing to start)
1. sets1.sh under flock (sets1.log ends with SETS1_DONE): all edits, guard off (= fe_check's covered verdict trusted as is),
   p2e arm (accept_p2e.sh, capture run) vs p2f arm (accept_p2f.sh P2F_EDIT=1). Out: sets1/<workload>/.
2. watcher.sh: after SETS1_DONE copies scratch/p2f/p2f_synth.guard.py -> wt/p2f/bench/sc1/accept/p2f_synth.py (adds the
   guard P2F_GUARD=deletes, default), commits it (watcher.out has the sha), then runs chain2.sh under flock.
3. chain2.sh (chain2.log; ends with CHAIN2_DONE, ~4 h after sets1): sets2 (guarded p2f arm on covered TV/query_add edits,
   p2e arms linked from sets1), mm.sh -> mm/ (forced mismatch er e0 stale line with guard none; smokes e9 digit flip; natural
   mismatch er e1 with guard none; control smokes e10; each with probation + 2 warm rounds), served_run.sh -> e2e_rep1*
   (suite RUNS=3 through accept_p2f.sh P2F_EDIT=1), acc_chain.sh -> acc*, acc_chain.log (1a RUNS=3), genid_run.sh, joint
   tests (tests_final/), flagsoff.sh (flagsoff.log), w4.sh (w4_base.log, w4_A.log, w4_B.log; out w4/, w4_raw/), then
   tables/ (sets1.md, sets2.md, w4.md, w4_raw.md, mm.md + TSVs).
Check: `tail chain2.log`, `ps aux | grep -E 'chain2|w4|p2f_edits'`. If a step failed, look at its log; rerun only that step
under `flock /tmp/cettapack-bench.lock`.

## Findings so far (sets1, guard off; partial at hand-off)
- P2F path: covered edits answer without capture or plain run before the answer; e.g. direct 416 -> 194 ms median, raveninduction
  2247 -> 195 ms, existential_residual 1368 -> 792 ms (its writer queries fall back to the chainer inside the replay when the
  prefix before them changed: the capw content cannot be carried). PENDINGPROBE never HIT. Not-covered edits: P2F router /
  P2E router median ratio 1.00-1.06 per set.
- Wrong first answers with the guard off (verification DIFF, replay and key dropped, no HIT): existential_residual e1, e4 (TV
  edits: chainer orders disjunction witnesses by TV, last float digits differ from the kernel's), machine_failure_inversion
  e19 e20 and raveninduction e19 e20 (added queries: the kernel answers, the chainer finds nothing). Deletes: all EQ so far.
  These are cases where fe_check's covered verdict does not hold for the kernel route; report them as findings for the
  fe_check owner (ProtoMegaBot2), do not edit fe_check.
- The guard (default) sends TV edits and added/changed queries to the P2E cold path; sets2 measures that.

## To finish (after CHAIN2_DONE)
1. Read tables/*.md, mm.md, e2e_rep1.log/.summ.out/.served.out/.table.md, acc_chain.log + acc.summ.out/acc.fb.out/acc.tveq.out/
   acc.proof.out, genid_run.log, tests_final/*, flagsoff.log, w4 logs. Check acceptance: suite gates PASS, floor >= 0.95x,
   served >= 55/91, 0 wrong; 1a 39/39 gates PASS; identity SAME; joint OK; flags-off SAME.
2. Slowest remaining step on the P2F answer path (tables "P2F path steps"; w3/w4 rows matter most): name it, propose its
   replacement, implement if under ~2 h (as an opt-in flag, measured on a subset).
3. Copy evidence into wt/p2f/evidence/p2f-2026-12-07/ (README.md drafted there; add tables, mm, logs (no huge outputs),
   scripts/ copies of scratch/p2f/*.sh, the per-edit TSVs, chain logs). Finish docs/p2f-edit-capture-skip.md section 4.
   Write RESULT.md (starts with ## Summary; then acceptance items one by one: first-answer table per set P2E cold vs P2F,
   median and worst; share of covered edits that skip the capture (with and without the guard); not-covered unchanged;
   0 wrong / verification outcomes (count first-answer mismatches with the guard off honestly); forced mismatch; suite + 1a
   RUNS=3; flags-off identity; joint tests; note-derived content (none: code, timings, ids, public fixture statements); slowest
   step; limits incl. w4 subset and the parallel streams). Copy to projects/cettapack/RESULT-p2f-edit-capture-skip.md.
4. Commit; git fetch --prune origin; ensure origin/main is an ancestor (merge if not and rerun relevant checks); try
   git push -u origin hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip (no force; this host has no credentials, say so).
5. hive-task result t-2026-12-07-cettapack-sc-p2f-edit-capture-skip "$(cat RESULT.md)"; update projects/cettapack/TASKS.md
   (P2F line) and memory/<date>.md (one line ending with <!-- project: github.com/bgoertzel-sing/openclaw-skills -->).
