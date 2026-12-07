# P2H: contracts, validity scope and weight domain on every pack

Task t-2026-12-07-cettapack-sc-p2h-contracts (the revised plan's Phase 2 (a)-(c), and the record of the trace-fitted fold
order of (d)). Branch hive/t-2026-12-07-cettapack-sc-p2h-contracts from cettapack main f21d9f5 (P2G merged, PR #37).
Evidence: evidence/p2h-2026-12-07/ (README.md: commands, hashes, flags; RESULT.md: the numbers).

## 1. What a pack is here, and what it now declares

Two kinds of pack exist:

1. **PLN-kernel packs**: the cache entries the live router creates and reads. The C key check (t_cc, bench/sc1/cpx) writes
   `CCACHE/KEY/{manifest.json, kb.dag, kb.map, export.err}` and later `replay.sha`; the warm answer path reads that entry
   on every request (t_cc cc --replay). The router's untimed EXPORTCMP step also writes a sigcache.py entry
   (`CACHE/KEY/...`) with the Python exporter. Both are packs and both now carry the declaration.
2. **M1 packs**: packs/*/manifest.json (the fnspec match kernels, tools/cpkc.py).

The declaration of a PLN-kernel pack (`decl.json` in the entry, canonical JSON, summarised in manifest.json under "p2h"):

| field | values | meaning |
|---|---|---|
| contract | ordered-stream (default), bag, set, observation:NAME | what the pack promises to match: the byte-identical output stream with effects (today's rule), the answer multiset, the answer set, or a named projection of the output |
| weight | counting (default), bool | how answers combine: counting = multiplicities are part of the value (a+a = 2a); bool = idempotent (a+a = a) |
| rules | one entry per rule-registry row used: op, match, kind, n, scope | the rule registry, per entry, with its validity scope |
| folds | one entry per fold: P9 F nodes (children in DAG order), base rates folded at export, P7 ground folds; scope, order, order_src | where an order was fitted to a trace, order_src = trace-fitted |
| scope | any, closed, unknown (+ scope_by: the entry that decides it; obs: an observation a rule is restricted to) | the pack's validity scope = the meet of its entries |
| decl_inputs | sha256(sha(registry) "\n" sha(override)) | equals the key component "decl" |

Where the values come from:

- **The rule registry** (bench/sc1/contracts/registry.txt) lists every DAG op of the PLN kernel (export_kb3.py's rule kinds:
  L, A, B, O, R, X, M, C, V, W, U, P, G, J, F, with label classes where one op has two meanings) with its kind and validity
  scope, and the three fold kinds (op:F P9 folds, label:(foldall-proof base rates folded at export, class:cpu-foldall P7
  ground folds) with their order and its source. Scope "any" is given only to pure formulas of their children (A, B, explicit
  Or, M, U, P, G, J, and Compute leaves). Everything that reads "all X in this KB" is "closed": fact leaves (another
  program may add or revise evidence for the atom), revision R (over every proof found; revision is not idempotent),
  max-confidence X, the existential or-fold, the base-rate implications/inversions C, V, W (their base rates are folds over
  this KB), P9 folds F and P7 ground folds. An op/label class not in the registry gets scope "unknown", which is refused in
  every context; the census fails on it.
- **Contract and weight**: the registry's defaults (ordered-stream, counting) unless the program has an override file
  (examples/NAME.decl: "contract ..." / "weight ..."), opt-in per pack (plan section 4, decision 4). No suite or 1a program
  has an override; only the fixtures do.
- **Why counting for every PLN pack, and Bool for none**: a PLN pack's answers combine by revision, and revision is not
  idempotent (two copies of one proof are more evidence than one), and MeTTa's result streams are bags whose multiplicities
  a caller can observe (collapse). Nothing we run proves idempotence, so a dedup pass is never legal on these packs. The
  proof-fact index the replay joins against is read by existence (pln-guard-k) and by join (pln-join-k matches every
  kernel answer against it). Without snapshot keys gen_lazy.py deduplicates it; with snapshot keys (kb@qN, the usual case)
  it holds one fact per kernel answer entry. So a kernel list with d copies of one answer prints d x d answers (the merge
  fixture seeded 3 and got 9). Today's exporter lists each answer node once per query, so this does not arise, and the
  census fails any counting pack whose Q line lists a node twice.
- **M1 packs**: contract bag (the kernel returns generic CeTTa's answer bag with its multiplicities), weight counting
  (multiplicity_source = space_records), scope any (one rule, the compiled conjunctive match; guarded at every instantiation
  by dependency vector, schema and region hash), no folds. Their "support" demand is the caller's Bool observation: the
  image of the counting result under the homomorphism n -> [n > 0], applied after the kernel (bag_support), not a dedup
  inside the kernel. Written by tools/cpkc.py (p2h_decl) and added to the four manifests; the target_expressed certificate's
  manifest-sha256 line was updated to the new manifest (its test results were not rerun; see Limits).

## 2. The declaration is part of the key

t_cc --decl REGISTRY adds key component "decl" = sha256(sha(registry) "\n" sha(override)), with the override found next to
the program (NAME.metta -> NAME.decl; absent = sha("")). So editing the registry or a program's override is a key change: the
old entry is never reused under a new declaration. The derived parts (which rules and folds occur) are a function of the
export, which is itself a function of the other key components (kb, exporter, kernel, tvlib, deny, chainer). sigcache.py
--decl computes the same component (checked on 3 programs: the signature JSON's decl, kb and dyn equal t_cc's). Without --decl nothing
changes: t_cc built from this branch writes the same entries and keys as before apart from its own executable hash, which
is a key component by design.

## 3. The refusal path at load

The router's context is fixed: its whole-file gate is byte-identical output, so every lookup passes
`--require ordered-stream --use closed` (the program is the closed program the pack was built for: the key covers the whole
program). The check is inside t_cc's lookup (cpx_cache.c p2h_check), on the HIT path before the replay check and right after
a MISS build: read the manifest's p2h summary, hash decl.json and compare with the summary's decl_sha, then

- contract: ordered-stream covers every requirement (bag, set and every observation are functions of the ordered stream);
  bag covers bag and set; set covers set; observation:O covers only observation:O;
- scope: use closed is covered by closed and any; use open (reuse outside the program it was built for) only by any;
  a rule restricted to observation:O needs the requirement to be observation:O (and the contract to be O);
- unknown scope, an invalid value or a decl.json whose sha is not the recorded one: refused.

A refused lookup prints `REFUSED KEY ... p2h=REASON p2h_us=..`. In the router (accept_p2f.sh, P2H on): at the cold lookup the
file is treated as chainer-only (P2H_REFUSED line in the log, KEEP marker), so the printed answer is the plain run's; at
every warm lookup a REFUSED status is not a HIT, so the round runs the chainer. The reason names the first contract or
scope violation, e.g. `contract:observation:final-stv<ordered-stream` or
`scope:closed:fold:p9-fold#2:p9-fitted:trace-fitted`.

The second context, where observation O is declared and required, is real: mk_replay.py (P2H_DECL = the entry's
decl.json) compares a closed query's native answers with the chainer's under the declared contract. Under
observation:final-stv (each answer's statement and STV, in order; proof terms not compared, contracts/p2h_decl.py observe)
a query whose native proof term differs but whose statement and TV are equal is served natively. Such a pack's replay
output differs from the plain run in bytes, matches it under the observation, and is refused wherever ordered-stream is
required. That is the 2/2 fixture (RESULT.md, acceptance 1).

## 4. Merge legality (weight domain)

The answer comparisons in mk_replay.py are where answers are merged: the decision to serve a query natively is a claim
that the native answer list equals the chainer's. Under the default contract that comparison is sequence equality, exactly
as before. Under a declared contract (only via an override): bag = multiset equality (multiplicity-preserving, legal for
counting and Bool); set = equality after a dedup pass, which contracts/p2h_decl.py dedup() performs only for weight bool and
refuses for counting (`MERGE_REFUSED dedup on a counting-domain pack (a+a != a)`; the query stays on the chainer). The other
dedup in the replay path, gen_lazy.py's proof-fact index, is a set by construction and is read by existence and by join
(section 1); it is not a merge of answers. The PLN kernel's own revision (R) and max-confidence (X) are the chainer's
semantics, reproduced exactly (S1/S2), not an optimizer pass; they are recorded as closed-scope rules.

## 5. Fold order (brag)

Every P9 fold node F in a pack's DAG is recorded in decl.json with its children in DAG order, order "p9-fitted" and
order_src "trace-fitted": export_kb3.py p9_side orders a fold's children as facts in KB order, then derived MP children by
strength high to low (ties by fact index), the order that was fitted to the chainer trace on brag in S2 (bench/s2/eq/f2,
ordtest3.out), not derived from chainer source. P9 proves the fold's sums order-free before routing (order_free) and refuses
otherwise, but the proof text follows the fitted order, so a Phase 3 certificate must carry it. Base rates folded at
export (_fold_br, KB order) and P7 ground folds are recorded with order_src "export". brag itself has no production pack
(its queries sit inside a definition; its export is empty); its six folds exist in the S2 artifact r1u.dag, baked into V
constants without a label. contracts/p2h_brag_order.py writes their order record and replays each fold in the recorded
order against r1u.dag bit-exact (6/6), and in two other orders, which differ in 5 of 6 folds (Fragile has only false
children): the order is load-bearing.

## 5b. What the fixtures showed about weaker contracts

A weaker contract is only right for a program that itself observes no more than the contract promises. negated_facts
wraps its queries in !(test (query ..) EXPECTED), which compares the whole answer including the proof term; declared
observation:final-stv, its native proof made its own test fail, and the comparison under the observation caught it. The
fixtures therefore use printing variants (p2h_unwrap_tests.py). A declaration is a claim about the consumer as well as the
pack, which is why weaker contracts stay opt-in per program.

## 6. Answer-path cost and the slowest added step

Measured (evidence overhead/, 39 suite programs, medians): the load check inside t_cc 12.6 us; the warm lookup 1047 us
without and 1061 us with the checks (difference within noise); the cold key build +117 us; mk_replay on a cold version
+2.4 ms (the slowest added step on the answer path, once per version); the background re-derivation 19 ms per pack (23-25
ms on w4). Design: the answer path reads only the manifest summary and hashes decl.json (on a HIT), or derives the
declaration in C from the export it has just made (on a MISS). The expensive check, an independent
re-derivation of decl.json in Python from kb.dag/kb.map + registry + override (contracts/p2h_decl.py verify), runs in the
background verification job (vcommit, nice 19) after the plain run's EQ and before put. A mismatch drops the replay and the
key exactly as a verification DIFF does (P2H_DECL_MISMATCH). Since a HIT needs put, no request is served from a pack whose
declaration has not been independently re-derived.

## 7. Flags

P2H_CONTRACT=1 is the default with P2F_EDIT=1 (the router configuration that acceptance and the live router use);
P2H_CONTRACT=0 gives P2G's router; with P2F_EDIT unset nothing of P2H runs (checked byte for byte against main f21d9f5).
t_cc without --decl, sigcache.py without --decl and mk_replay.py without P2H_DECL behave as before.
