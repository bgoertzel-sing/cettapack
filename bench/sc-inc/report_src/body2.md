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
