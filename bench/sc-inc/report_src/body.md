## 1. What a 1a cache entry holds, and what a miss costs

For each file key (static signature + query hash, PLN_SC1.md section 2), the 1a cold path builds:

| artefact | built by | what it depends on |
|---|---|---|
| dag + map | export_kb3.py / cpx_exp.c | every compileadd, base rate and prior of the KB; the queries (Q lines) |
| proof facts | proof_proto2.py | dag + map |
| routed file, replay template, deferred groups | gen_lazy.py | the program text, position by position |
| replay file: one `(cap J ...)` line per static compileadd | capture run (the chainer runs the whole file) + mk_replay.py | what the chainer prints for compileadd J |
| gate verdict | the same capture run: its expanded output must equal the plain chainer output | the whole file |

Cold ledger of the unedited files (1a v3.2 acceptance; w4 from v3.1):

{LEDGER}

On a miss the chainer capture run is 85-99% of the cost. Export, proofs and gen together take 0.1-0.6 s
(w4: about 15 s). The capture run is also the gate reference. It is the only chainer run of the edited file, and it
produces the cap lines and the reference output in one go.

## 2. Dependency map (Do 1, acceptance 1)

Edit classes, 21 seeded single-atom edits per workload (bench/sc-inc/edits/*.json, committed). Fact adds swap
one argument constant of an existing fact for another constant seen in the same functor slot, so the new fact can
join. On w3/w4 they are picked from the plain (not reified) facts:
- tv: a fact's STV changes in place (5)
- fact_add: a new fact is appended after the KB's last compileadd, before the queries (4)
- fact_rm: a fact is deleted in place (4)
- rule_add: a copy of an existing rule, with a new name and STV, appended (3)
- rule_rm: a rule is deleted in place (3)
- query_add: an existing query with one constant swapped, appended at the end (2)
- not in the lists: base-rate/prior directive edits. The rule below treats them as invalidating every query of the KB.

Machine_failure_inversion has 20 edits: one fact_add found no new fact. Workloads: smokes, deductionrevision,
toothbrush, machine_failure_inversion (4 small S2 files, 1-4 queries, 1-2 KBs), w3 (3957 static forms,
3 queries) and w4 (39920 static forms, 20 queries). The other 8 S2 files (brag, direct, existential_residual,
flyingraven, raveninduction, raveninduction_implication, w2, stationops) got edit lists from the same generator
and the dag part of the map (depmap + relevance, python only): {OTHER8}. Their cap lines were not measured
edit by edit. Their compileadds have the same shape as the 4 small files', and the per-image iso canary in
section 6 covers all 13.

How the map is measured:
- dag: each edited file gets a full re-export through an instrumented copy of export_kb3.py. The copy writes the
  first node id of each query to stderr; on every base its dag and map are checked byte-equal to the original's.
  Export runs `ids.clear()` before each query, so a query's nodes form one contiguous id range. Nothing outside
  that range refers to them, so a segment can be reused by adding an offset to every id. Segments are compared
  after making ids relative.
- cap lines: the 1a capture program (mkcap.py, byte-equal to gen_lazy's capture file) of the base and of each
  edited file, run through the chainer. Each (cap J ...) line is compared through the edit: lines before it,
  after it (shifted for an insert or delete), and the edited line itself. The queries are dropped (--noq). On the
  small files a failing (test ...) after an edit aborts PeTTa before anything is printed. The noq cap lines of
  every base equal the full 1a capture's cap lines (4/4 small files{NOQEQ}).

{T1}

What the table says:
1. **Cap lines are per form.** Over {CAPN} edits, no cap line other than the edited form's own changed: none
   before the edit and none after it. A TV edit changes exactly its own line. Shuffled and half-subset programs
   give the same line for every form ({ISO}). The chainer code agrees: compileadd prints
   externalize(internalize(mm2compile kb stmt)), computed from the statement alone, and its side effects
   (add-to-kb, subject/concept records) are not printed (petta_chainer.metta:130).
2. **Not always**: compile.metta has state-dependent paths. Specialization templates (&spec_template,
   &spec_done, a rule premise headed by a specializing predicate, set via set-specializing-predicate) emit one
   ground rule instance per matching stored fact. Inheritance-lift instances are deduplicated against
   &inheritance_lift_instance, and rule evidence names are registered. fixtures/fx_spec.metta shows the first one:
   `(Symmetric friend)` added after the rule prints a different line in context than alone (fx.py: J=2
   mismatched). Exact duplicate rules (fx_dup, fx_dup2) did not change any line{DUP}.
3. **dag segments follow the query's cone.** On w3, {W3SAME} of 21 edits leave the dag byte-identical. The noise
   facts and rules are outside the 3 targets' cones, and a query add only adds its own segment. On w4 (20
   queries) 18 of 21 edits leave the dag byte-identical; the other 3 change 1-2 of 20 segments.
   The opposite case is w2: every edit changes all 14 of its segments, and the relevance rule predicts exactly
   that (268 of 268). There a dag cache keyed by query would never hit. On the small files
   most edits change the segments of their own KB and never another KB's. A (test ...) or (collapse (query ...))
   query reads the whole file's KB in export_kb3. Only a bare top-level (query ...) snapshots the KB at its
   position (kb@qN). So an edit placed after a test query still changes that query's segment.
4. Proofs follow the dag segment. The routed file and replay template are text that gen_lazy rewrites
   form by form; regenerating them takes 0.02-4 s and is not worth caching.
