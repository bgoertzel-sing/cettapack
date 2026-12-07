# P2G: fixes to the P2F edit path (capexp, capture rebuild, honest edit set, incremental gen_lazy)

Task t-2026-12-07-cettapack-sc-p2g-edit-fixes. Branch hive/t-2026-12-07-cettapack-sc-p2g-edit-fixes from cettapack main ec282a1
(P2F merged, PR #35). Evidence: evidence/p2g-2026-12-07/ (README.md: commands, hashes, flags; RESULT.md: numbers).
Everything new is behind P2F_EDIT=1 (unset: accept_p2f.sh behaves as main's, checked byte for byte, evidence flagsoff/).
Only one existing file changes (bench/sc1/accept/accept_p2f.sh); gen_lazy.py, mk_replay.py, p2d_state.py, accept_p2e.sh
and bench/sc-fe (fe_check, owned by ProtoMegaBot2, used only through 'fe_check check' and fe_base.py) are untouched.

## 1. capexp.out on the P2F path (review finding 3)

The round gate in accept_p2f.sh compares each timed plain round with o/NAME.capexp.out (the capture's expansion), and
KEEPs the program on any difference. The P2E path writes that file from the capture (mk_replay's third argument); P2F's path
wrote nothing, so a P2F-served version was compared with the previous version's expansion and kicked back to the chainer
after round 1. Now the P2F path removes the old file and writes this version's: the printed answer (the synthesized replay's
output) at answer time, replaced by the rebuilt capture's expansion when the rebuild below succeeds. COLD field p2g_capexp
says which. Checked by the forced-mismatch/control runs (mm/: smokes ctl_sm and mm_sm routed with HIT in every round) and by
every lineage version (rounds column of the tables).

## 2. Rebuilding the full capture in the background (review finding 2)

P2F stored synth.out (the synthesized capture) as the next version's lineage capture. Where p2f_synth could not carry a
query's writer lines (capw: the query changed cross-query chainer state and the forms before it changed), mk_replay keeps
that query on the chainer inside the replay, and since the lineage capture lacked those lines, every later version
inherited the loss. P2G_REBUILD=1 (the default with P2F_EDIT=1):

1. The answer path is P2F's, unchanged and capture-free: key miss, fe_check, proof_proto2 + gen_lazy, p2f_synth, mk_replay,
   one run of the synthesized replay, printed.
2. Right after the answer is printed, the version's own capture program (acc_NAME.capture.metta, written by gen_lazy for
   this version) starts in the background at nice 19, beside the plain verification run that P2E/P2F already start at the
   miss. Its CPU is accounted separately (o/NAME.rcpu).
3. vcommit (the background job): the printed answer is compared with the plain run (p2e_verify.py). DIFF: as P2F (replay
   and key dropped, KEEP), and the rebuild process is killed. EQ: wait for the rebuild; if it exited 0, mk_replay rebuilds
   the replay from it and its expansion must equal the plain output byte for byte; then that replay (all capw writer lines,
   so w3's writer queries are served natively again) replaces the synthesized one, capexp.out is the rebuilt expansion, and
   the full capture becomes the lineage snapshot's capture.out. A capture that exits non-zero is used only if the plain run
   exited with the same status (a program whose own test fails); in practice such a capture is truncated and mk_replay
   rejects it. Otherwise (timeout, different status, mk_replay error, expansion difference) the synthesized replay is
   restored, as in P2F.
4. Then t_cc put stores the replay (PUTREPLAY line: src=rebuild|synth and both shas) and p2f_lineage.py records the version.
   So no HIT can serve this version before the verification is EQ, and the replay a HIT serves is the rebuilt one.
The cost moves to the background: one more chainer run (the capture) at nice 19 per covered edit, and the time to the first
HIT becomes max(plain run, capture run) instead of the plain run. P2G_REBUILD=0 gives P2F's behaviour (the w3 comparison
in chains_rb0/ uses it).

## 2b. Carried query decisions that cite a deleted form (P2G_DEPDROP, p2f_synth.py)

Found on the first existential_residual lineage: after six successive covered deletions, P2F's carried capqc line for
(KnownWitnessDisjunction fido) cited the deleted fact fidoRarelyChasesMilo in both answers; the chainer's answer changed
(a new zero-witness disjunction) and the kernel's did not, so the synthesized replay served a stale decision and printed a
wrong first answer (twice; both caught by the verification, DIFF, no HIT). fe_check called the deletion covered; its
functor-level relevance for that query does not reach Chases through the KnownExistential premise (a finding for the fe_check
owner; fe_check is not edited). P2G_DEPDROP=1 (default): when a deleted form's proof name (an atom, or a compound name as a
whole token sequence) occurs in a carried capq/capqc line, that line and the query's capw lines are not carried, and
mk_replay keeps the query on the chainer inside the answer replay. The answer path still runs no capture and no whole-program
plain run. A dependence that leaves no name in the previous answers is not detected; the verification remains the guarantee.

## 2c. A KEEP marker of an older version

P2E's warm rounds compare the program's mtime with the KEEP marker, but the probe right after the answer, the cost gate and
FINAL only tested for the file, so a marker left by an older version (e.g. its verification DIFF) held every later version
on the chainer. With P2F_EDIT=1 the router removes a marker older than the program at the start of a new version (KEEP_STALE).

## 3. The edit set (review finding 1)

bench/sc1/accept/p2g_editgen.py and p2g_chain.sh. Rule: for program W, the candidates are the single deletions of a fact or
rule form (!(compileadd KB (: ...)), kind by bench/sc-inc/forms.kind), in the order of a seeded shuffle with seed
int(sha256("p2g:"+W)[:8], 16). Version k is the original text with k forms deleted (each replaced by ';; sc-inc deleted
form', every other byte unchanged). The harness takes, for each version, the next candidate in that order that (a) fe_check
calls covered against version k-1's lineage record and (b) leaves the program working: its plain run exits 0 (a failing
!(test ..) exits 1). For w4, (b) is not pre-checked (a plain run takes about 20 minutes); it is classified afterwards from the
verification's plain run and the capture's exit status. Only deletions: under P2F's default guard any other covered edit
takes P2E's cold path, so its P2G arm would be P2E itself. Every candidate tried is logged with its verdicts (gen.tsv);
covered edits that break the program are measured separately (from the base version, first two per program in rule order).
Each version is answered twice: p2e (accept_p2e.sh, P2E's capture path, on a copy of the state) and p2g (accept_p2f.sh
P2F_EDIT=1 in the persistent state, i.e. answered from version k-1's stored capture), arms alternating; then the replay a HIT
would serve is timed 3 times per arm (P2E's capture-built replay, P2G's put replay, and P2G's synthesized answer replay =
what P2F stored).

## 4. gen_lazy, incremental per form (gen_lazy_inc.py)

cProfile of gen_lazy.py on s1_w4 (39919 forms, 7.4 s under the profiler, 5.0 s without): 4.6 s in five whole-file passes of
its form splitter tops(src) and 2.4 s in p2d_state's call graph over the program text (strip_comments and a second splitter
over 7 MB). The per-form output generation is about 0.4 s. gen_lazy_inc.py therefore memoizes per form at those two places
(memo file CCACHE/p2f/NAME.genmemo, written after every run):
- forms: the previous version's text and form spans. The new text's common prefix and suffix with it are found by binary
  search over slice comparisons; forms wholly inside the prefix are reused, the middle is re-split from the end of the last
  reused form, and once the scan reaches, at top level, the start of a previous form wholly inside the common suffix, the
  remaining previous forms are reused, shifted. From such a point the scan would read the same characters as before, so the
  result equals the full split exactly. The five calls share the list.
- graph: each definition form's (head, symbols) memoized by its text, and the fixpoint reused when the definition forms and
  the image are unchanged; used only where it provably equals p2d_state's computation (no ';' inside any form, only
  whitespace and comments between forms), otherwise p2d_state's own function runs.
Everything else is gen_lazy.py's own code, run unchanged: gen_lazy_inc.py parses gen_lazy.py, renames its top-level def tops
(AST rewrite) and binds the memoized splitter in its place, so outputs that depend on the export (proof facts, @qN snapshot
keys, query tables) are regenerated from the current export each time and any later change to gen_lazy.py is picked up
(the memo is keyed by the sha of gen_lazy.py, p2d_state.py and itself). Identity: p2g_geninc_cmp.py compares every output
file of the full gen_lazy.py with gen_lazy_inc.py's (absolute prefix normalized) plus the log lines; the router runs it after
the answer with P2G_GENINC_CHECK=1 (every lineage version, w4 included, and the acceptance runs), and
p2g_geninc_identity.sh runs it on every suite and 1a program three ways (no memo; memo from a variant with the middle form
deleted, then the original; and the reverse), with a negative control.

## 5. Results

See evidence/p2g-2026-12-07/RESULT.md (tables in evidence/p2g-2026-12-07/tables/). In short: mm_sm routed with HIT in all
rounds (capexp EQ); w3 replay served after EQ 0.98-1.77x the capture-built one (rebuild off: 155-171x, loss inherited from
v2 on); 33 rule-generated working covered deletions over 5 programs, 33/33 first answers EQ, 0 HIT before EQ, w4 first
answer 84x faster than P2E's capture path; gen_lazy_inc byte-identical everywhere it was compared, w4 gen 5.0 s -> 0.33 s.
