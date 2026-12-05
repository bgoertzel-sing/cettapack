# sc-p1 Do 4: partial-stream fallback (plan proposal #8)
Rule (pln_stream.metta): native answers are emitted one at a time, each after its guard passes. If the guard
fails at answer K+1, answers 1..K have already been delivered. The chainer then runs once, and its stream must
start with exactly the delivered prefix (ordered-stream contract). If it does, the delivered prefix is
suppressed and only the chainer's remainder is emitted (`(route partial (delivered K) (total N))`). If it does
not, nothing is patched over: `(route refused ...)`, and the chainer's answers are not emitted. A native stream
whose guards all pass returns `(route native (delivered N))`.

Fixture (gen_stream.py, run_stream.sh; host protomega2, img2 = S2 image + build-scp1 cetta a9b3a811+0014,
2026-12-04 20:56-20:58 UTC). No query in the 13 S2 workloads has more than one answer, so the fixture uses the
smokes KB with the open query `(Inheritance $x (IntSet smokes))`, which has 4 chainer answers. The native
stream is a fixture input, taken literally from the plain run's answer lines.
| arm | native stream | answers | route | answer lines vs plain |
|---|---|---|---|---|
| plain | (chainer only) | 4 | plain total 4 | reference |
| native | all 4 | 4 | native delivered 4 | EQ |
| partial0 | guard fails at 1 | 4 | partial delivered 0 total 4 | EQ |
| partial1 | 1 delivered, guard fails at 2 | 4 | partial delivered 1 total 4 | EQ |
| partial3 | 3 delivered, guard fails at 4 | 4 | partial delivered 3 total 4 | EQ |
| refuse | bogus answer delivered, guard fails at 2 | 1 (the bogus one) | refused | refused, nothing appended |
- No duplicates (uniq = answers in every arm), nothing missing. The whole stdout of every arm except the
  `(route ...)` result line is byte-identical to plain (41 lines).
- Per-arm answer lines: ans/*.ans. All runs rc=0.
- Finding: the chainer is stateful within a process. A first fixture version computed the native prefix with
  an in-process chainer call. The fallback's second identical query then returned different proofs and TVs
  for Edward (merge/revision) and Frank, so partial1 differed from plain (tmp/scp1/stream/r1). For the router
  this means the fallback has to be the first chainer call for that query in the process. The lazy wrapper
  meets this: a query goes to the chainer at most once.
- Scope: the production wrappers (S2 in-place, Do 3 lazy) return the native list as one value, after the
  native lookup has fully succeeded, so there is no mid-stream guard to fail today. This rule is what the
  router must do once guards are checked lazily per answer (Phase 3 test per the plan).
