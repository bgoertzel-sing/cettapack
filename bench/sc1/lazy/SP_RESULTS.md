# v3.2 Do 4: partial-stream rule in the production pln-qi (review 2 finding 2)

Script: bench/sc1/lazy/sp_fixture.sh (host protomega2, img2, 2026-12-05 03:02 UTC). Logs and outputs:
tmp/scp1/v32/sp (sp.log). The fixture uses the smokes KB with the open query `(Inheritance $x (IntSet smokes))`.
The chainer gives 4 answers (Anna, Edward, Bob, Frank). Every arm runs the gen_lazy route file through pln-qi.
Its answer lines are compared with the chainer-only (plain) run. Compileadd echo lines are excluded, because the
route file defers them.

| arm | native stream | guard | pln-qi path | answers vs plain |
|---|---|---|---|---|
| none | production proof printer (2 roots printed as one total-implication proof for Anna; no proof fact for Edward) | fails at 2 | prefix mismatch, refused (refused 1 2): chainer stream | EQ |
| d1 | same, Anna denied | fails at 1 | full fallback (fellback) | EQ |
| hd2 | correct per-root proofs, Edward denied | fails at 2 | prefix accepted (partial 1 2): chainer stream | EQ |
| hd1 | correct per-root proofs, Anna denied | fails at 1 | full fallback | EQ |
| hnone | correct per-root proofs, nothing denied | all pass | native | DIFF: 2 of 4 answers |
| old | v3.1 pln-qi (39b462a), production stream | none per entry | native | DIFF: 1 malformed answer |

Findings:
- The old pln-qi silently returned a wrong stream for a multi-answer query: one answer with a malformed proof,
  where the chainer gives 4. The new per-entry guard turns this into a chainer fallback.
- Two kernel-side limits apply to open (multi-answer) queries; none of the 13 workloads or w4 has one.
  1. proof_proto2.py prints a 2-root query as a single total-implication proof (it assumes 2 roots = an
     implication query's pos/neg pair).
  2. The exporter answers an open query only from atoms stated in the KB. The derived Bob and Frank are missing,
     so "all guards pass" can still be incomplete (hnone).
  Until both are fixed, open queries should go to the chainer. Phase 2 contracts could check this as a
  "single-answer queries only" rule in the router.
- pln-qi returns its answers as one value, so nothing has been delivered when a guard fails. The prefix check is
  therefore recorded as a marker, (pln-partial KB STMT K N) or (pln-stream-refused KB STMT K N), and the result
  is the chainer's whole stream in both cases.
- On the 13 acceptance workloads, the route outputs with the new gen_lazy + pln_lazy equal the v3.1 route outputs
  for the 10 that have a cache, except machine_failure_inversion, where the cross-KB proof leak is fixed (fix b).
  brag has no kernel query (no load args).
