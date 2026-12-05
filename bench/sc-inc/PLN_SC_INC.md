# CeTTa supercompilation: incremental update of the Phase 1a cache (design, sc-inc)

Task t-2026-12-05-cettapack-sc-incremental-cache-design. Code read from hive/t-2026-12-04-cettapack-sc-p1-staging-v3
(0eeb1f8); scripts, edit lists and raw results in bench/sc-inc/ (README.md there lists the commands).

## Summary

Asked: when a KB changes by one atom, can the Phase 1a cache recompile only the affected part and still give the
same bytes as a full rebuild, and is a MORK-style prefix tree the right structure for that? Answer: yes, it can.
What the chainer prints for each compileadd depends only on that form (one guarded exception), so a flat per-form
memo rebuilds an edited w3 file's replay in about 1 s instead of 56 s, and the result is byte-equal.
Prototype on w3: 6/6 memo-built replay files byte-equal to the 1a cold path; capture step 75 s -> 0.22 s (median). A MORK prefix tree is sound but saves nothing here, and re-exporting the dag is cheap enough that it needs no incremental reuse.

Recommendation: **keep the full rebuild for now**. Every edited file must pass the 1a whole-file gate before it
routes. That gate needs one chainer run of the edited file, and that run already produces every replay line, so
any incremental structure can save only the seconds of export and gen. If cos/Ben decide an edited file may route
before its own chainer run, build option (b1), the per-form memo (section 6 has the plan and exit tests). That
would cut the first run after an edit from about 56 s to 1.0 s (56.3x) on w3 and from about 31 min to 14 s (128.4x) on w4 (partly estimated). That routing choice is
the open decision. The risk it carries is in section 7.

## Key findings

What I measured (byte-compared, seeded single-atom edits with the lists committed: 125 on smokes, deductionrevision,
toothbrush, machine_failure_inversion, w3 and w4 for everything, plus 139 on the other 8 S2 files for the dag part):
- On a miss, 85-99% of the cost is the chainer capture run of the whole file (w3 55 s, w4 1832 s). Export, proofs
  and gen take 0.1-0.6 s (w4 about 15 s).
- What the chainer prints for each static compileadd (the replayed cap line) depends only on that form. Over
  104 edits, no other line changed. Shuffled and halved programs printed every line identically, and a form
  compiled alone printed the same line as in context in 59/59 edited forms (smokes, deductionrevision, toothbrush, mfi, w3) plus 40/40 unedited w4 forms. One exception, built as a fixture: a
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

Prototype (Do 4, w3, fact_add and tv edits): 6/6 memo-built replay files byte-equal to the 1a cold path; capture step 75 s -> 0.22 s (median).

Open: the routing decision above is for cos/Ben. Some w4 numbers are estimated from the 1a ledger. Section 7
lists what else is uncertain.
The task branch hive/t-2026-12-05-cettapack-sc-incremental-cache-design exists only locally on the protomega2
host (work/scinc-wt). Pushing was refused because the cettapack deploy key is read-only, the same as for sc-p1.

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

### Table 0. 1a cold ledger of the unedited files (ms; 1a v3.2 acceptance log, w4 from the v3.1 w4 gate log)

| workload | export (python, in sigcache) | proofs | gen | capture (chainer, whole file) | mk_replay | capture share |
|---|---|---|---|---|---|---|
| smokes | 694 | 62 | 29 | 12223 | 31 | 93.7% |
| deductionrevision | 91 | 17 | 20 | 2187 | 26 | 93.4% |
| toothbrush | 77 | 17 | 19 | 1122 | 19 | 89.4% |
| mfi | 80 | 19 | 40 | 855 | 16 | 84.6% |
| w3 | 317 | 17 | 313 | 54972 | 220 | 98.4% |
| w4 | 7273 | 89 | 3829 | 1832029 | 4059 | 99.2% |
| brag | 65 | 16 | 19 | 5743 | 20 | 98.0% |
| direct | 61 | 17 | 41 | 609 | 16 | 81.8% |
| existential_residual | 80 | 17 | 39 | 1180 | 17 | 88.6% |
| flyingraven | 65 | 36 | 19 | 6877 | 23 | 98.0% |
| raveninduction | 73 | 16 | 18 | 2484 | 18 | 95.2% |
| ravenind_impl | 787 | 17 | 100 | 778 | 17 | 45.8% |
| w2 | 916 | 19 | 21 | 0 | 0 | 0.0% |
| stationops | 420 | 57 | 44 | 450 | 16 | 45.6% |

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
and the dag part of the map (depmap + relevance, python only): 0 stale segments over 139 edits. brag and stationops export no query (empty dag), so for them only the cap side matters. The first run of the rule on these files found one more gap: when a rule's conclusion was an Exists, its body was not flattened, and 2 existential_residual edits (a tv and a rule_rm) left stale segments. With the fix the rule was re-checked on all 14 workloads. Their cap lines were not measured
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
  every base equal the full 1a capture's cap lines (4/4 small files).

### Table 1. Dependency map: what one edit changes (measured, byte-compared)

dag: changed query segments / segments, after relocation (depmap.py; full re-export per edit). cap: capture lines changed besides the edited form's own line, out of the lines before and after it (capdiff.py --noq).

| workload | edits | dag tv | dag fact_add | dag fact_rm | dag rule_add | dag rule_rm | dag query_add | dag byte-identical | cap lines changed (other than edited) | edited line changed (tv) |
|---|---|---|---|---|---|---|---|---|---|---|
| smokes | 21 | 0/1 0/1 0/1 1/1 0/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/2 1/2 | 4/21 | 0 of 198 (21 edits) | 5/5 |
| deductionrevision | 21 | 1/2 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 1/2 | 1/2 1/2 1/2 | 1/2 1/2 1/2 | 1/3 1/3 | 0/21 | 0 of 152 (21 edits) | 5/5 |
| toothbrush | 21 | 1/1 1/1 1/1 1/1 1/1 | 1/1 0/1 1/1 0/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/1 1/1 1/1 | 1/2 1/2 | 2/21 | 0 of 219 (21 edits) | 5/5 |
| mfi | 20 | 2/4 2/4 2/4 2/4 2/4 | 2/4 0/4 2/4 | 2/4 2/4 2/4 2/4 | 2/4 2/4 1/4 | 2/4 2/4 2/4 | 1/5 1/5 | 1/20 | 0 of 184 (20 edits) | 5/5 |
| w3 | 21 | 0/3 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 0/3 | 0/3 0/3 0/3 | 0/3 1/3 0/3 | 1/4 1/4 | 18/21 | 0 of 83085 (21 edits) | 5/5 |
| w4 | 21 | 0/20 0/20 0/20 2/20 0/20 | 0/20 0/20 0/20 0/20 | 0/20 0/20 0/20 0/20 | 0/20 0/20 0/20 | 0/20 0/20 0/20 | 1/21 1/21 | 18/21 | not run | not run |
| brag | 19 | 0/0 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 | 0/0 0/0 0/0 | - | 19/19 | not run | not run |
| direct | 19 | 3/3 3/3 3/3 3/3 3/3 | 0/3 2/3 2/3 1/3 | 3/3 3/3 3/3 3/3 | 3/3 1/3 3/3 | 1/3 1/3 3/3 | - | 1/19 | not run | not run |
| existential_residual | 19 | 2/5 4/5 3/5 2/5 4/5 | 0/5 0/5 0/5 0/5 | 4/5 4/5 4/5 4/5 | 1/5 1/5 1/5 | 3/5 2/5 2/5 | - | 4/19 | not run | not run |
| flyingraven | 21 | 3/3 3/3 3/3 3/3 1/3 | 3/3 3/3 3/3 3/3 | 3/3 3/3 3/3 3/3 | 3/3 3/3 3/3 | 3/3 3/3 3/3 | 1/4 1/4 | 0/21 | not run | not run |
| raveninduction | 15 | 1/1 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | 1/1 1/1 1/1 1/1 | - | - | 1/2 1/2 | 0/15 | not run | not run |
| ravenind_impl | 6 | - | - | - | 1/1 1/1 1/1 | 1/1 1/1 1/1 | - | 0/6 | not run | not run |
| w2 | 21 | 14/14 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 14/14 | 14/14 14/14 14/14 | 14/14 14/14 14/14 | 1/15 1/15 | 0/21 | not run | not run |
| stationops | 19 | 0/0 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 0/0 | 0/0 0/0 0/0 | 0/0 0/0 0/0 | - | 19/19 | not run | not run |

What the table says:
1. **Cap lines are per form.** Over 104 edits, no cap line other than the edited form's own changed: none
   before the edit and none after it. A TV edit changes exactly its own line. Shuffled and half-subset programs
   give the same line for every form (iso.py: 10 runs on 5 workloads (shuffle + half), 5993 forms, 0 mismatches). The chainer code agrees: compileadd prints
   externalize(internalize(mm2compile kb stmt)), computed from the statement alone, and its side effects
   (add-to-kb, subject/concept records) are not printed (petta_chainer.metta:130).
2. **Not always**: compile.metta has state-dependent paths. Specialization templates (&spec_template,
   &spec_done, a rule premise headed by a specializing predicate, set via set-specializing-predicate) emit one
   ground rule instance per matching stored fact. Inheritance-lift instances are deduplicated against
   &inheritance_lift_instance, and rule evidence names are registered. fixtures/fx_spec.metta shows the first one:
   `(Symmetric friend)` added after the rule prints a different line in context than alone (fx.py: J=2
   mismatched). Exact duplicate rules (fx_dup, fx_dup2) did not change any line; fx_dup 4/4 equal, fx_dup2 17/17 equal.
3. **dag segments follow the query's cone.** On w3, 18 of 21 edits leave the dag byte-identical. The noise
   facts and rules are outside the 3 targets' cones, and a query add only adds its own segment. On w4 (20
   queries) 18 of 21 edits leave the dag byte-identical; the other 3 change 1-2 of 20 segments.
   The opposite case is w2: every edit changes all 14 of its segments, and the relevance rule predicts exactly
   that (268 of 268). There a dag cache keyed by query would never hit. On the small files
   most edits change the segments of their own KB and never another KB's. A (test ...) or (collapse (query ...))
   query reads the whole file's KB in export_kb3. Only a bare top-level (query ...) snapshots the KB at its
   position (kb@qN). So an edit placed after a test query still changes that query's segment.
4. Proofs follow the dag segment. The routed file and replay template are text that gen_lazy rewrites
   form by form; regenerating them takes 0.02-4 s and is not worth caching.

## 3. Options (Do 2, acceptance 2)

Common rule for every option: a check that is unsure, or that finds anything it cannot classify, falls back to a
full rebuild, never to a cached artefact. Every new key still gets the 1a key checks: the full replay key and
the replay sha.

### (0) Full rebuild (1a today)
- Invalidation: any change to the static signature or the query hash is a new key and a full cold path.
- Soundness: by construction. Everything is rebuilt, and the capture run is the gate reference.
- Failure mode: none beyond 1a's.

### (a) Multi-rooted prefix tree (MORK)
- Structure: one root per (chainer image id, exporter id, KB, logic config). Below a root, the path is the KB's
  form sequence: one edge per form, labelled sha256(form). A node holds what the chainer produced up to that
  form: cap lines, and for each bare (query ...) at that point its dag segment. Ben's multi-rooted prefix tree
  maps onto this directly: KBs and builds are the roots, and shared program prefixes share nodes.
- Invalidation: an edit at form p of KB k invalidates the subtree of k's root below p. Other roots are kept.
- Soundness: the chainer runs the forms in order and deterministically. The same prefix gives the same chainer
  state and so the same output, without any dependency analysis. The one condition is that the root key holds
  all global state the compile reads: &logic_config (set-specializing-predicate, connectives) and the chainer
  image. Cross-KB tables such as &inheritance_lift_instance are keyed by KB.
- Failure mode: hidden global state that is not in the root key, e.g. a counter or a table shared across KBs.
  The partial result then differs from a full run. Test: the iso.py shuffle canary below; any mismatch makes
  the root unusable.
- What it saves here: little. Cap lines turn out not to depend on the prefix (section 2), so keying them by
  prefix only throws away reuse for every form after the edit. Computing the lines after p would also need the
  chainer state at p. The chainer keeps its KB in ordinary spaces (&kb, rules, spec tables), and MorkSpace
  rejects the generic space verbs the chainer uses (MORK_TUTORIAL.md section 2). So that state cannot be cloned
  through MORK, and getting it means re-running forms 0..p-1, which is the full rebuild. For the dag, only bare
  (query ...) forms snapshot at a position. On w3 and w4 every query is a (collapse (query ...)) at the end, so
  no segment is ever reused.
- How cetta calls MORK: from MeTTa, with `!(import! &self mork)` (lib/mork.metta), `mork:new-space`,
  `mork:add-atoms`, `mork:match`, `mork:clone` (structure-sharing snapshot), `mork:prefix-restrict`,
  `mork:dump!` / `mork:open-act` (ACT trie file, attached without reparsing) and `mork:path-of-atom` (the
  256-radix trie key). From C, through rust/cetta-space-bridge/include/mork_space_bridge.h (mork_context_new,
  mork_context_add_sexpr, mork_context_remove_sexpr, mork_context_dump, mork_context_load_program,
  mork_cursor_*). Checked today on the production binary (img2/cetta = build-scp1 cetta-src build, variant
  mork). A 12-line script (bench/sc-inc/fixtures/mork_smoke.metta) creates a space, clones it, dumps an ACT,
  reopens it and prints a path; it runs when started from the cetta-src tree. From the PeTTaChainer image dir,
  `include mork` fails with "library file not found": the image's lib/ has no mork.metta. So a router that
  uses MORK must add lib/mork.metta to the image, and with it to the replay key.

### (b) Flat per-atom signature with dependency-driven invalidation
Two parts, one per artefact kind:

(b1) **cap memo**, content-addressed. key = sha256(chainer image id, preamble id, KB, form text), where the
preamble is every non-compileadd, non-query directive in order: import!, set-base-rate, priors, logic config.
value = the cap line. A new program's replay file is its template plus one memo lookup per static
compileadd. A form not in the memo is compiled alone: preamble plus that one form, one short chainer process.
- Invalidation: none is needed. A changed form has a new key, a deleted form is not looked up, and a reordered
  form hits its own entry.
- Soundness condition C1: the compile of a form reads no state left by earlier forms. Guard (static, cheap): the
  program has no set-specializing-predicate, and no rule premise is headed by a specializing predicate. The
  chainer image id in the key covers changes in compile.metta. If the guard fails, the file gets a full capture.
- Failure mode: an unguarded context dependence (a new compile path in a later chainer) would replay a cap line
  that the chainer would not print. Tests that catch it:
  (i) fx.py on fixtures/fx_spec.metta must report a mismatch. This is a known-positive canary: if it stops
  mismatching, the canary is broken.
  (ii) iso.py --shuffle on the acceptance files must report 0 mismatches, once per new chainer image id
  before the memo is trusted for that id.
  (iii) The 1a whole-file gate stays as the reference wherever a chainer run happens anyway (section 6).

(b2) **dag segments**, invalidated by functor-level backward relevance (relevance.py). R(q) is the closure of the
query pattern's functors, with connectives flattened, over the KB's rules in both directions. Inversion runs a
rule from its conclusion back to a premise. An edit invalidates q if the edited fact's or rule's functors meet
R(q). Inheritance facts also invalidate q when q uses base rates, and any directive change invalidates the whole
KB. Bare queries before the edit position are exempt.
- Soundness: R(q) over-approximates what export_kb3 reads for q. Result: 0 stale over 264 edits on 14 workloads
  (all 13 S2 files and w4, 20 queries), with exact segment starts (an instrumented copy of export_kb3 prints each query's first
  node id; its dag/map are byte-checked against the original on every base). Precision is low on w3 (20 predicted
  against 3 changed) and on w4 (142 predicted segment invalidations against 4 changed).
- Segment boundaries must come from the exporter, not be inferred from answer roots: with inferred boundaries,
  5 machine_failure_inversion edits looked stale only because a forward-KB edit moved where segment 2 started.
- Failure mode: a rule that under-approximates the exporter's reads keeps a stale segment. Test: depmap.py +
  relevance.py over the committed edit lists. The first version of the rule (--naive: conclusion direction only,
  query connectives not flattened) misses changed segments in **24 of 264 edits** (machine_failure_inversion 16 of 20, flyingraven 6,
  existential_residual 2).
  The test catches this kind of bug. It caught a second one when it was extended to the other 8 S2 files: an Exists
  conclusion's body was not flattened (2 stale on existential_residual, fixed).
- Cost: recompiling one segment needs an exporter that can ground and emit one query. export_kb3 grounds per
  KB, so partial export is not built and its cost is not measured. Full re-export takes 5-15 s on w4 in python
  (1.8 s C check + export in 1a) and 0.03-0.4 s elsewhere, so (b2) can save at most that.

## 4. Savings (Do 3, acceptance 3)

### Table 2. Cost per edit: full rebuild vs per-form memo

All times in ms; m = measured, e = estimated. Common to both: export (m, per edit, python export_kb3 = the 1a cold export), proofs + gen + mk_replay (e: 1a cold ledger of the unedited file). Full = the 1a cold capture (chainer run of the whole file; e: the ledger value; noq = its compile-only part, m: base). Partial = compile only the new or changed form alone (m, cappart.py; deletes and query adds need no chainer run).

| workload | export (m, median) | proofs+gen+mk_replay (e) | capture full (e) | capture compile-only (m, base) | partial cap (m, median / max) | full rebuild | partial | ratio | partial cap byte-equal to in-context |
|---|---|---|---|---|---|---|---|---|---|
| smokes | 58 | 122 | 12223 | 817 | 124 / 171 | 12403 | 304 | 40.8x | 12/12 |
| deductionrevision | 62 | 63 | 2187 | 565 | 116 / 197 | 2312 | 241 | 9.6x | 12/12 |
| toothbrush | 70 | 55 | 1122 | 410 | 225 / 324 | 1247 | 350 | 3.6x | 12/12 |
| mfi | 63 | 75 | 855 | 719 | 126 / 327 | 993 | 264 | 3.8x | 11/11 |
| w3 | 358 | 550 | 54972 | 46307 | 84 / 128 | 55880 | 992 | 56.3x | 12/12 |
| w4 | 6318 | 7977 | 1832029 | not run | 88 / 233 | 1846324 | 14383 | 128.4x | no per-edit ref; memochk 40/40 |

What the table says:
1. **The capture run is the cost, and the per-form memo removes it.** A full rebuild re-runs the chainer over
   the whole edited file: 0.9-12 s on the small files, 55 s on w3, about 30 min (1832 s) on w4. With the memo, an
   edit costs one short chainer run of the new form alone (0.1-0.3 s measured; none for deletes and query adds)
   plus the parts that are rebuilt anyway: export, proofs, gen and mk_replay.
2. On w4 what is left is python: export 6.3 s + proofs/gen/mk_replay 8 s. (b2) segment reuse could at most save
   the export part. gen and mk_replay are text passes over 40k forms and could be made incremental the same way,
   but that is outside this order.
3. Measured vs estimated: export, compile-only base and partial cap are measured here per edit. Full capture,
   proofs, gen and mk_replay come from the 1a cold ledger of the unedited file. An edit changes one of 3957/39920
   forms on w3/w4, so the ledger value is a fair estimate. Where both exist it is low: the measured full capture
   of an edited w3 file (proto.py, section 5) is median 75 s (6 edits, load1 about 8), against 55 s in the ledger, so the estimate if
   anything understates the cost of a full rebuild. Timings are single runs at load1 7-10. On w4 the partial cap of an edited form is timed only (cappart.py), because an in-context reference would need a 30-min capture per edit. Instead memochk.py compiles 40 seeded unedited w4 forms alone, and each matches the 1a in-context capture byte for byte (40/40, median 0.19 s per form).
4. The saving is real only if an edited file may route before its own chainer run. Today the 1a whole-file gate
   needs that run, and the same run already prints every cap line. With the gate, the memo saves nothing on the
   first run after an edit. Section 6 makes this the deciding question.

## 5. Prototype (Do 4)

proto.py, on w3 (3957 static forms), with the committed fact_add and tv edits 5, 6, 7, 8, 0, 1. The memo is built from the unedited file's 1a capture: form sha256 -> cap line. For each edit, the common part (export, proofs, gen_lazy) runs once. The full path then runs the 1a cold capture of the edited file and mk_replay. The partial path looks up every static compileadd in the memo, compiles each miss alone after the preamble (one short chainer run), and runs mk_replay on the result. The two replay files are compared byte for byte. The guard (set-specializing-predicate anywhere, or a miss that cannot be compiled alone) would refuse and fall back to the full path; it did not fire.

| edit | class | memo misses | common (export+proofs+gen) ms | full capture ms | partial cap ms | replay bytes | byte-equal |
|---|---|---|---|---|---|---|---|
| 5 | fact_add | 1 | 1026 | 74893 | 277 | 1689237 | True |
| 6 | fact_add | 1 | 436 | 72690 | 400 | 1689237 | True |
| 7 | fact_add | 1 | 888 | 72105 | 141 | 1689236 | True |
| 8 | fact_add | 1 | 693 | 80381 | 167 | 1689237 | True |
| 0 | tv | 1 | 464 | 74224 | 155 | 1689127 | True |
| 1 | tv | 1 | 867 | 91928 | 288 | 1689127 | True |

Result: 6/6 replay files byte-equal. Capture step: median 74.6 s full vs 0.22 s partial; common part 0.8 s in both. The prototype is a script in bench/sc-inc, not wired into the router, and its memo key is the form text alone (one chainer image). The build plan adds the image id, preamble id and KB to the key.

## 6. Recommendation and build plan (Do 5)

Keep full rebuild (option 0) for now. It is good enough while the 1a whole-file gate is required for every new
key: that gate needs one chainer run of the edited file, and the same run already produces every cap line, so
incremental structure saves only export/gen (seconds, about 1-15% of a miss). If cos/Ben decide an edited file may
route before its own chainer run, build (b1), the flat per-form cap memo. Not recommended: (a) MORK prefix tree.
It is sound but saves nothing here: cap lines don't depend on the prefix, chainer state can't be cloned through
MORK (the chainer uses ordinary spaces; MorkSpace rejects the generic verbs), and every w3/w4 query sits at the
end. MORK is fine as an optional ACT store for the memo (mork:open-act + path lookup). Also not recommended:
(b2) per-query re-export. It had 0 stale in the measurement, but full re-export costs at most about 5-15 s (w4)
and partial export would need a new exporter mode.

If full rebuild stays, nothing needs building. The committed scripts (depmap, relevance, capdiff, iso, fx,
memochk) are re-runnable checks for the day the chainer or the exporter changes.

Build plan for (b1), only after the routing decision:
1. Memo store + guard C1 (~2 bd): sha-keyed dir, atomic rename; key = chainer image id, preamble id, KB, form
   text; no set-specializing-predicate, else a full capture. Exit: proto.py byte-equal replay vs the 1a cold
   path on all committed edit lists (4 small + w3); memochk.py on w4 N=40 byte-equal (today 40/40); fx_spec refused by the guard and still
   mismatching in fx.py (canary alive); iso shuffle 0 mismatches on the 13
   acceptance files per chainer id.
2. Key split in t_cc (~2 bd): file key = memo keys + template sha; a memo entry is valid under its chainer id.
   Exit: canary_key-style 10/10 (a changed image, preamble or form makes it miss and runs a full capture).
3. Routing of edited files (~3 bd, needs the decision): memo + kernel on the first run, with a background chainer
   gate that demotes the key on any difference. Exit: background gate PASS on every committed edit; an injected
   wrong memo line gives FAIL, demotion, and the chainer path next run.
4. Optional MORK ACT store (~1-2 bd). Exit: identical replay bytes; lookup time vs the dir store on w4 (39920
   entries).

## 7. What is uncertain

- Cap context independence is measured (all edits, iso on 5 workloads incl. w3 3957 forms, fixtures), not proven.
  compile.metta state paths: spec templates (guarded), lift dedup, rule evidence names, ctxid. Hence the
  chainer id in the key plus the shuffle canary.
- --noq comparisons, because a failing (test ...) aborts PeTTa before printing. noq cap lines == full 1a capture
  cap lines on the bases. A query between compileadds that leaves chainer state behind is not measured.
- export_kb3 gives test/collapse queries the whole file's KB, while the chainer sees only the prefix: they can
  differ when compileadds follow a test.
- Chainer budget: a `query N` budget or the pruning can make the chainer's printed answer for an edited
  file differ from the kernel's fixpoint. This is why routing before the gate is a real risk.
- Load: some runs started at load1 8-10, before the load gate was added; timings are single runs.
