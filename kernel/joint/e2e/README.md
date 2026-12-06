# kernel/joint/e2e: the joint tier through CeTTa (jsg-integrate)

## Prerequisites
    cd kernel/joint && make && (cd ../joint_bounds && make)
The joint_bounds build is needed by the bounded (unknown-dependence) route, so tests/test_s56.py and the
e2e unknown-dependence runs fail without it; tests/test_jsg.py needs kernel/joint/build/libjsg.so.

## Scripts
- run_e2e.sh / grid_e2e.sh: one game / the review grid end to end (record, route, replay); out: *.e2e.json.
- route_prog.py: accept or decline a program; rules vs facts are decided by statement shape (Implication), not by '$'.
- cmp_acc.sh NEW REF: flag-off byte check against a v3.2 run directory; cmp_acc_sha.sh NEW: same check against the
  committed reference in evidence/integ-review1 (no run directory needed).
- rbr_probe/run.sh [IMG]: small programs showing what the pinned PeTTaChainer (b0e24f9b image) answers.

## Known limits (review-1 F6)
- Case boundaries: the Recorder finds them from `;@resolve` comments written by the game generator. A
  chainer-driven discovery would need the chainer to report which ground case each fact belongs to (the
  case key, e.g. the last argument h1..hN), or a declared case-key position per predicate; neither exists today.
- The tier gets atoms from Prolog as terms, renders them to text (jsg_tier.render) and re-parses them in Python.
  This costs one render+parse per told atom (tier_s in tier-stats is the whole tier, ~10 ms for 1320 atoms on
  explaining-away s). A term-level bridge would remove it; it is not on the critical path at these sizes.
