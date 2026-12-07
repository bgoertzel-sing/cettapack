# P2F: a covered edit rebuilds its replay without a chainer run

Task t-2026-12-07-cettapack-sc-p2f-edit-capture-skip. Branch hive/t-2026-12-07-cettapack-sc-p2f-edit-capture-skip, started
from cettapack main a4a538f (P2E merged, PR 34). Evidence: evidence/p2f-2026-12-07/. P2F adds files only; no existing file
changes (bench/sc-fe, the fast-edit check, is used through its interface and not edited).

## 1. Where P2F sits in the router

bench/sc1/accept/accept_p2f.sh is accept_p2e.sh plus one opt-in path (P2F_EDIT=1; unset or 0 gives P2E's router, and
accept_p2e.sh itself is unchanged).

On a key MISS (t_cc cc: a new program version):

1. If the program has a lineage, i.e. a previous version that verified EQ, the fast-edit check runs:
   `fe_check check CCACHE/p2f/NAME/rec PROGRAM` (bench/sc-fe/fe_check.c, built unchanged). Not covered, no lineage, or a
   chainer-only program: P2E's cold path, unchanged.
2. Covered: proof_proto2 and gen_lazy run as in P2E (they need only the export the key check already made). Then, in place of
   the capture run, p2f_synth.py writes the new version's capture tag lines from the previous capture plus the edit (section 2),
   mk_replay.py writes the replay from them, mk_skel writes the warm-round arms.
3. Structural checks: p2f_synth accepted, mk_replay exited 0, the program text has no tag head, the replay run did not time
   out and printed no tag line.
4. The answer: one run of the new replay (cetta on acc_NAME.replay.metta). Its stdout and exit status are what the router
   prints. The capture run and the plain run are not on this path.
5. The plain program started at the miss, as P2E's background verification (nice 19). When it ends, p2e_verify.py compares
   the printed output and exit status with it. EQ: `echo EQ > state`, then `t_cc put` writes the replay sha, then
   p2f_lineage.py records this version as the base for the next edit. DIFF: replay and key dropped, KEEP until the next
   version, VERIFY_MISMATCH in the log and on stderr (P2E's vcommit, unchanged).
6. Any P2F step failing (synth refused, mk_replay error, replay timeout): P2E's cold path for this version (P2F_FALLBACK line).

"No HIT before EQ" is P2E's structural ordering, unchanged: t_cc answers HIT only for the replay sha that put writes, and put
runs only after the verification wrote EQ. A lookup right after every answer (PENDINGPROBE) checks the race.

## 2. Building the capture lines without a capture run (p2f_synth.py)

A capture prints, besides the program's output: (cap J LIST) for each static compileadd J, (capqc QX ..) / (capq QX ..) for
each closed / open routed query (the kernel's answers next to the chainer's), and (capw RQ ..) / (capw-end RQ) (what each
routed query changed in the chainer's cross-query state). mk_replay needs only these lines.

- cap lines: a per-form memo over the previous capture. A form whose tokens equal a previous form's reuses that line (the
  sc-inc measurements found a cap line depends only on its own form, except with a specializing predicate, which fe_check
  refuses). A form that differs from a previous one only in its final TV term gets the previous line with that TV term
  replaced (numbers printed as the chainer prints them), if the term occurs exactly once in the line. Anything else would be
  compiled alone (one short cetta process, no query) -- with the default guard such an edit takes the P2E path instead.
- query lines: each routed query of the new version is matched to a previous one by (kind, KB, statement, budget,
  occurrence), and its capq/capqc line is carried with the new index. Its capw lines are carried when the previous capture
  shows no change of cross-query state by it, or nothing runs after it now, or every top-level form before its directive is
  unchanged. Otherwise they are dropped, and mk_replay keeps that query on the chainer (inside the replay).
- Guard (P2F_GUARD=deletes, the default; see section 4): an edit that changes a TV or adds or changes a query is refused here
  and takes the P2E path.

Lineage (p2f_lineage.py, in the background job after EQ and put): capture lines, the version's text, J -> form, the routed
queries' json, and fe_base.py + fe_check record of the version (the base side of the fast-edit check; merge flag from the
capture plus the verified plain output). Written to a temp dir and renamed into place.

## 3. Measurement

bench/sc1/accept/p2f_edits.sh: for workload W, the base program goes through accept_p2f.sh once (P2E cold path, EQ,
lineage). For each edit of bench/sc-inc/edits/W.json, the edited text becomes the program's next version, and two arms start
from copies of the base state: p2e (accept_p2e.sh, the capture run) and p2f (accept_p2f.sh P2F_EDIT=1). Arms alternate
order. First-answer time = the COLD line's cold_wall_ms (key miss to the printed answer). p2f_edit_table.py makes the tables
and cross-checks the p2f arm's printed answer against the p2e arm's plain run.

## 4. Results, guard, slowest step

Full numbers: evidence/p2f-2026-12-07/RESULT.md and tables/.

Why the guard. sets1 ran the first version of the code (7ced786, no guard), trusting fe_check's covered verdict as is. 83 of
89 covered edits answered correctly from the synthesized replay; 6 did not: two TV edits of existential_residual (the chainer
orders disjunction witnesses by TV and prints different last float digits than the kernel's patched line) and four added
queries (machine_failure_inversion e19 e20, raveninduction e19 e20: the kernel answers, the chainer finds nothing). Each was
caught by the background verification (DIFF, replay and key dropped, no HIT), but each was a wrong first answer printed to the
user. The capture's own check (kernel answer next to chainer answer, per query) is what P2E relies on, and that evidence is
only carried over safely when the edit leaves every surviving form and query as it was. So the default guard
(P2F_GUARD=deletes) admits only edits whose synthesized version has no TV-patched or compiled form and no unmatched routed
query, i.e. pure deletions of facts or rules; everything else takes P2E's cold path. P2F_GUARD=none restores the unguarded
behaviour for experiments. With the guard, 58 of the 89 covered S2 edits (65%) skip the capture and 89/89 first answers equal
the plain run; on w4 the 4 covered deletions measured all skip it.

Slowest remaining step. On the small S2 programs the answer path is dominated by the replay run itself (the answer); where
P2F gives about 1.0x (base_rate_acceptance_game, deductionrevision, flyingraven, s0_w3_benchgen) the replay keeps most queries
on the chainer inside the replay, as P2E's warm path does for those programs, so there is nothing left to skip. On w4 (39919
forms), where P2F matters most, the first answer (median 26.6 s against 2091 s for the capture path) is spread over: gen_lazy
about 5.4-9.0 s, p2f_synth 4.1-6.1 s, the replay run 2.8-4.6 s, the C export in the key check about 3.0-4.5 s, mk_replay
2.6-3.4 s. The slowest is gen_lazy (with proof_proto2 at 41 ms), which regenerates the lazy program for all forms although a
covered deletion removes a few. Proposed replacement: a per-form memo of gen_lazy's output keyed by the form's tokens and the
export ids it uses (the same idea as p2f_synth's cap-line memo), regenerating only the forms the edit touches; and in
p2f_synth, take the changed-form list from the fast-edit check's diff instead of re-tokenizing all forms. Not implemented: gen_lazy's
output carries cross-form state (P2D deferred compileadds, query instrumentation, closed/open query tables), so an
incremental version needs its own identity check against the full one on every suite program and a w4 re-measurement whose
background verification alone takes about 20 min per edit; that is well over the order's 2-hour bound.
