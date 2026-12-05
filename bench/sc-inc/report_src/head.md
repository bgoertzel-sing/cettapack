# CeTTa supercompilation: incremental update of the Phase 1a cache (design, sc-inc)

Task t-2026-12-05-cettapack-sc-incremental-cache-design. Code read from hive/t-2026-12-04-cettapack-sc-p1-staging-v3
(0eeb1f8); scripts, edit lists and raw results in bench/sc-inc/ (README.md there lists the commands).

## Summary

Asked: when a KB changes by one atom, can the Phase 1a cache recompile only the affected part and still give the
same bytes as a full rebuild, and is a MORK-style prefix tree the right structure for that? Answer: yes, it can.
What the chainer prints for each compileadd depends only on that form (one guarded exception), so a flat per-form
memo rebuilds an edited w3 file's replay in about 1 s instead of 56 s, and the result is byte-equal.
Prototype on w3: {PROTOSHORT} A MORK prefix tree is sound but saves nothing here, and re-exporting the dag is cheap enough that it needs no incremental reuse.

Recommendation: **keep the full rebuild for now**. Every edited file must pass the 1a whole-file gate before it
routes. That gate needs one chainer run of the edited file, and that run already produces every replay line, so
any incremental structure can save only the seconds of export and gen. If cos/Ben decide an edited file may route
before its own chainer run, build option (b1), the per-form memo (section 6 has the plan and exit tests). That
would cut the first run after an edit from {W3X} on w3 and from {W4X} on w4 (partly estimated). That routing choice is
the open decision. The risk it carries is in section 7.

## Key findings

What I measured (byte-compared, seeded single-atom edits with the lists committed: 125 on smokes, deductionrevision,
toothbrush, machine_failure_inversion, w3 and w4 for everything, plus 139 on the other 8 S2 files for the dag part):
- On a miss, 85-99% of the cost is the chainer capture run of the whole file (w3 55 s, w4 1832 s). Export, proofs
  and gen take 0.1-0.6 s (w4 about 15 s).
- What the chainer prints for each static compileadd (the replayed cap line) depends only on that form. Over
  {CAPN} edits, no other line changed. Shuffled and halved programs printed every line identically, and a form
  compiled alone printed the same line as in context in {PARTEQ}. One exception, built as a fixture: a
  specializing predicate (set-specializing-predicate) makes a line depend on earlier facts. A guard has to send
  such files to a full rebuild.
- The dag changes only in the segments of queries whose rule cone the edit touches. On w3 and on w4, 18 of 21
  edits each leave it byte-identical. A functor-level invalidation rule had 0 stale segments over 264 edits on all 13 S2
  workloads and w4. The committed check caught two bugs on the way: the first version missed changed segments in
  16 of 20 machine_failure_inversion edits, and a later one missed 2 existential_residual edits (Exists bodies).

MORK: usable from cetta today. mork:* from MeTTa, and the mork_space_bridge C ABI, ran on the production binary
when started from the cetta-src tree. The PeTTaChainer image lacks lib/mork.metta. A prefix tree (option a) is
sound without any dependency analysis but saves nothing here, for three reasons. Cap lines do not depend on
the prefix. The chainer's state cannot be cloned through MORK, because the chainer uses ordinary spaces. And
w3/w4 put every query at the end. MORK would only serve as an optional store for the (b1) memo.

Prototype (Do 4, w3, fact_add and tv edits): {PROTOSHORT}

Open: the routing decision above is for cos/Ben. Some w4 numbers are estimated from the 1a ledger. Section 7
lists what else is uncertain.
The task branch hive/t-2026-12-05-cettapack-sc-incremental-cache-design exists only locally on the protomega2
host (work/scinc-wt). Pushing was refused because the cettapack deploy key is read-only, the same as for sc-p1.
