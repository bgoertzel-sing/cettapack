# P3A: a certificate per native answer, and a replayer that shares no code with the kernel

Task t-2026-12-07-cettapack-sc-p3a-certificates (the revised plan's Phase 3 (a) and (b); the quantum soundness fixtures of
Phase 3 (c) are a later task). Branch hive/t-2026-12-07-cettapack-sc-p3a-certificates, from P2H's branch at 916651e (P2H's
review passed but it is not merged into main f21d9f5). Evidence: evidence/p3a-2026-12-07/ (README.md: commands, hashes,
flags; RESULT.md: the numbers).

## 1. What is certified

A **pack** is a PLN-kernel cache entry (t_cc: manifest.json, kb.dag, kb.map, decl.json). A **native answer** is an answer
of a query the router serves from the in-process kernel (pln-qi in the replay file). The certificate is canonical JSON
(sorted keys, no spaces), cert.json in the cache entry (and o/NAME.cert.json in the run directory):

| part | field | content |
|---|---|---|
| pack | signature | static parameters = the key components (kb, exporter, kernel, tvlib, deny, chainer, decl), dyn, sig (the manifest's), and the dynamic binders: every query form of the pack as [qi, kb, statement] |
| | sig_hash | sha256 of the canonical signature; every answer carries it as pack_sig |
| | contract, weight, context | from decl.json; the context the router uses: require ordered-stream, use closed |
| | rules, folds, scope, scope_by-free meet | one entry per registry row used (rule_id = rule#ROW:OP:CLASS:KIND, scope, n) and per fold (P9 F nodes, base rates folded at export, P7 ground folds; select, kind, order, order_src, scope); pack scope = meet; **vacuous** for an empty pack |
| | metric, eps | "bit-exact float64", 0 (every pack here is exact) |
| | residual | sha256 of the replay program put will store, and of the output the router printed |
| | deps | sha256 of kb.dag, kb.map, decl.json, manifest.json, registry.txt, the program's override (or ""), tv_formulas.metta |
| | answers_hash | sha256 over the answers' self hashes |
| answer | qi, kb, stmt, root, j, empty, query_roots | the query, its answer node, the answer's index among the query's non-empty roots, and every root of the query with its empty flag (the answer list) |
| | nodes | the demand sub-DAG of the root, in evaluation order (children first): id, op, children in order, constants (hex), the kernel's own value (witness, hex), empty flag, label class, rule_id, scope, side conditions, and for folds the fold-order witness |
| | tv | the certified answer: exact bits (float.hex) |
| | served | the value the router's capture printed for this answer (the in-process kernel's list, printed by CeTTa in shortest round-trip form) |
| | chainer | the chainer's printed value, where the router served the query natively (the capture's chainer answers); for w1/w3/w4 and brag, the S1/S2 references |
| | scope, pack_sig, self | the meet of the answer's rule and fold scopes; the pack binding; sha256 of the record |
| cert | self | sha256 of the whole certificate |

Side conditions (each a value the replayer recomputes and compares; a missing one is a rejection):

| op | side conditions |
|---|---|
| every interior node | children.nonempty (one flag per child) |
| A, B (And/Or left folds), O (existential Or fold from (STV 0.0 1.0)) | fold.zero_conf_step: per step, whether the c <= 0 branch of AndFormula/OrFormula was taken |
| R (revision) | rev.zero_count_step: per step, whether merge-stv-fields took its count <= 0 branch |
| X (max confidence) | max.choice: the index of the selected child |
| C, W | hneg.a_full: NegativeBranchStrength's a.s >= 1 branch |
| V, W, U (inversion) | inv.b_degenerate (b.s outside (0,1)), inv.a_positive, inv.consistent (InversionConsistency; false = the node is empty) |
| F (P9 base-rate fold) | fold.csum_positive (BaseRateTv's no-evidence branch), fold.order_free (do all orders of the members give the same bits? proven anew by the replayer) |
| P (OrProjection) | orproj.d_full (d.s >= 1), orproj.zero_conf |

Fold-order witness: every fold node's children are listed in order (A, B, O, R, X: order "dag-order"; F: order "p9-fitted"
with one member record per child: kind fact/derived, fact name, KB index). For brag the base rates are baked into V
constants; its certificate adds the two folds that produced each constant (a: the 10 observation facts, kb-order; b: the
signal fact then one MP child per observation, p9-fitted) as nodes, and the V node names them (param_src).

## 2. Who writes it: the emitter (proposer side)

bench/sc1/cert/p3a_emit.py, with bench/sc1/cert/t_cert.c. t_cert #includes the in-process kernel CeTTa serves from
(src/cettapack_pln.c of the image's build tree, scratch/p2c/build/cetta-sc1/src; the image's cetta is the same build,
sha 40a16c29) and prints, after evaluation, every query's roots with the served value and every evaluated node's value
and empty flag, as %a hex floats. The emitter derives the side conditions from those values by comparisons only
(for example inv.consistent = not empty; fold.zero_conf_step = a prefix test of the children's confidences), takes rule IDs
and scopes from the registry, the KB order of P9 fold members from the program (only for packs with an F node), the
served and chainer values from the router's capture (closedq/openq json and logs give the query mapping and the SERVE
decision), and hashes. It is the kernel side; it may share code with anything.

## 3. Who checks it: the replayer

bench/sc1/cert/p3a_replay.py imports only the standard library (hashlib, json, os, struct, sys, time), opens only the
certificate and the data files of its context, and implements every truth-value function from tv_formulas.metta
(the image copy, sha256 47cc63d8...; each function names its lines). The DAG ops map to the reference as follows:

| op | reference | tv_formulas.metta lines / chainer file |
|---|---|---|
| L | the stored fact TV | - |
| A | AndFormula, left fold from the first premise | L88-93; compile.metta append-premise-bundle (L992-1010) |
| B | OrFormula, left fold | L95-106 (or-stv-fields) |
| O | FoldAll with init (STV 0.0 1.0) and OrFormula | L95-106; compile.metta fold-existential-premise-bundle (L1042-1060) |
| M | CTVModusPonensFormula with the rule's CTV | L62-69, ideal-mp-confidence L47-60 |
| C | ImplicationCTVFormula (HeuristicNegativeBranch), then MP | L243-256, L224-234, L236-239 |
| V | CTVInversionFormula with constant rates, then MP | L284-326 (consistency L156-170, ratio variance L293-301) |
| W | ImplicationCTVFormula, then CTVInversionFormula, then MP | as C and V |
| U | CTVInversionFormula with the rates of children 2 and 3, then MP | as V |
| F | BaseRateAcc from (BaseRateEvidence 0.0 0.0), BaseRateTv | L172-182, count-confidence L26-27 |
| J | AndMarginalProjection | L120-123 |
| G | NotFormula | L153-154 |
| P | OrProjection (ExistentialResidualFormula) | L129-151 |
| R | merge-stv-fields, left fold over the proofs | L335-353; chainer_utils.metta revision-merge-tv (L453-467) |
| X | the first proof with the strictly greatest confidence | the DAG op's semantics (the chainer keeps one of dependent proofs, backward_proof_store.metta L1266-1296) |

Shared helpers: ideal-clip L17-18, confidence-to-count L20-21, ideal-var L29-31, ideal-conf-from-var L36-45,
ideal-prod-confidence L78-83.

Checks, in this order (the first failure is the verdict; exit 1):

1. SCHEMA_INVALID; CONTEXT_MISSING without the DAG, map, registry and tv library (unless --standalone, whose verdict
   ACCEPT_STANDALONE exits 3 and is never an acceptance: without the DAG, dag-ordered folds cannot be bound).
2. SELF_HASH_MISMATCH: each answer's self, answers_hash, the certificate's self.
3. SIG_HASH_MISMATCH: sig_hash = hash(signature); every answer's pack_sig; every answer's query among the binders; the
   decl component = sha(registry sha, override sha) of deps; the tvlib component = deps tv_formulas.metta; the manifest
   (the cache key) equal to the certified signature.
4. DEP_HASH_MISMATCH, RESIDUAL_MISMATCH: every dependency and residual hash against the files of the context.
5. METRIC_INVALID: metric "bit-exact float64" and eps 0.
6. RULE_ID_MISMATCH: each node's rule_id = the registry row its op and label class select (first matching row).
7. SCOPE_VIOLATION: each node's and pack rule's scope = the registry's; fold scopes closed; answer and pack scope = the
   meets; decl.json's scope, contract and weight equal; the context covered (closed: any, closed or vacuous; open: any
   only); unknown refused everywhere; vacuous only for a pack without answers.
8. DAG_MISMATCH, FOLD_ORDER, ANSWER_LIST_MISMATCH: every DAG node of the certificate equals its kb.dag line (op, constants,
   children) and its kb.map label class; children that are a permutation of the DAG's are FOLD_ORDER; the query's roots
   are the DAG's. Then the order rules from the certified data alone: p9-fitted folds have facts first (KB order), then
   derived MP members by strength high to low, a strength tie only between equal TVs, ties by fact index; kb-order folds
   only facts, in KB order. A permuted fold order is rejected whether or not it changes the value.
9. SIDE_CONDITION_MISSING, SIDE_CONDITION_FALSE, EMPTY_CHILD, TV_MISMATCH: recompute every node from the leaves in the
   certified order; every required side condition present and equal to the recomputed branch; a baked constant equal to
   its certified fold; the empty flag and the value bit-exact against the witness; then the answer bit-exact against the
   recomputed root, the kernel's served value and the chainer's value; the answer list (j-th non-empty root).

order_free (the P9 side condition) is proven anew: either every term (s*c and c) is an integer multiple of a power of two
whose scaled absolute values sum below 2^53 (no partial sum in any order rounds), or a depth-first search over the
distinct member orders ends in a single state. brag's p9-fitted folds are not order-free (5 of 6; certified so, and
recomputed so): there the certified order carries the bits, and the order rule binds it.

Independence check (bench/sc1/cert/p3a_independence.py): static imports (stdlib only, no dynamic loading), an audit hook
on a real replay (every opened, compiled and imported file), and a shared-code comparison with pln_kernel3.c, tvf3.h,
tvi3.h, the in-process kernel cettapack_pln.c, export_kb3.py, p2h_decl.py and sigcache.py (shared normalized lines and
token 8-shingles, each shingle classified). Two faithful implementations of the same MeTTa expressions share arithmetic
token runs; those are the "metta" class (every identifier a name from tv_formulas.metta). Result: RESULT.md.

## 4. Empty packs (P2H review nit 2)

A pack with no rule and no fold used to get scope "any" (the meet of nothing). It now gets scope **vacuous** (scope_by
"empty-pack") in both derivations (t_cc's C derivation, cpx_cache.c, and p2h_decl.py's), the census accepts vacuous only
for an empty pack, and t_cc's load check treats it as not covering open reuse (only "any" does): --use open on an empty
pack is REFUSED (scope:vacuous:empty-pack), --use closed accepted, as for closed packs. Non-empty packs are unchanged: the
same scopes, keys and load decisions as P2H. The replayer accepts vacuous only on a pack without answers and refuses it
in an open context.

## 5. Where it runs: the background verification, before put

accept_p2f.sh, P3A_CERT=1 (the default with P2F_EDIT=1; P3A_CERT=0 = P2H's router; P2F_EDIT unset: nothing of P2F, P2G,
P2H or P3A runs). In vcommit (the background job at nice 19), after the plain run's EQ and P2H's re-derivation, and
after the P2G rebuild (so the residual hash is the replay put will store): p3a_cert emits cert.json into the cache entry
(--answers native: the queries the replay serves natively) and replays it in the router context (the entry's files,
registry, override, tv library, replay file, printed output). ACCEPT: put as before. REJECT (or an emitter failure):
exactly like a verification DIFF: the replay and the key are dropped, KEEP until the next version, P3A_CERT_REJECT with
the reason in the log. Since a HIT requires put, no request is served from a pack whose certificate was not accepted, and
nothing on the answer path waits for the check. P3A_FORCE_BADCERT=NAME (test only) moves the first answer by 1 ulp after
emitting, to show the drop through the production path. P3A_TCERT names the t_cert binary.

## 6. gen_lazy: proof facts with snapshot keys deduplicated

P2H found that with snapshot keys (kb@qN) gen_lazy.py emitted one proof fact per kernel answer entry, so a kernel list
with d copies of one answer printed d x d answers. The proof-fact index is a set (read by existence and by join), so the
snapshot branch now deduplicates it (list(dict.fromkeys(...)), order kept), as the non-snapshot branch already did. The
kernel list keeps its d entries, so d copies now print d answers. Production exports list each answer node once per
query, so no production file changes (flags-off identity and gen_lazy_inc identity hold; RESULT.md).
