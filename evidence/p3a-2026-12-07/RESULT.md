## Summary

The order asked for a certificate behind every answer the router serves from the PLN kernel, and for an independent checker that recomputes each answer from its certificate, bit for bit, without sharing code with the kernel or the exporter, and rejects bad certificates. This is done and committed on branch hive/t-2026-12-07-cettapack-sc-p3a-certificates. Each pack now gets a cert.json: the pack's signature, contract, rule IDs and scopes, metric "bit-exact float64" with eps 0, and residual and dependency hashes. Each native answer gets its demand sub-DAG with the kernel's own value at every node, the side conditions it relied on, and the fold order. The replayer (bench/sc1/cert/p3a_replay.py) imports only the Python standard library and implements every formula from the chainer's tv_formulas.metta. It accepted all 56 suite ids the router served natively in the acceptance run (58 answers), the 38 w1/w3/w4 answers and brag's 6 accepted? answers. Each was bit-exact to the kernel's served value and to the chainer's printed value. It rejected 60 of 60 seeded bad certificates, 10 of each of the six kinds, each with the matching reason, and accepted all 62 unmodified certificates. It also rejected all 174 permuted P9 fold orders, 166 of which leave the folded value bit-identical. The check runs in the background verification before put, and a rejected certificate drops the replay and the key. On the answer path, timings with and without the check differ only within run-to-run noise. The check takes 22-40 ms per suite workload, against 94 ms to 61 s for the chainer.

Suite and 1a acceptance hold with the checks on. The suite served 56/91 ids, with 0 served outside the kernel-exact set and 120/120 gates PASS; 1a passed 39/39 rounds. Flags off is byte-identical to main (5/5 in both variants), and the joint tests pass. An empty pack is now scope "vacuous" and is refused for open reuse; P2H gave it "any". The gen_lazy fix makes d duplicated kernel entries print d answers, not d x d. The slowest step is starting the Python processes: about 25 ms per process for start-up, imports and compiling the module, against 1-3 ms of actual checking per suite pack. I propose a long-lived checker process in its place; it is not built. Open: certifying non-native answers whose sub-DAG the kernel never evaluated (the chainer-only w2 pack) needs a small change to the witness harness. DAG-ordered folds (And, Or, revision, max) are bound to the pack's DAG rather than to an independent order rule. The branch is committed locally; see Push.

Supersedes: t-2026-12-07-cettapack-sc-p2h-contracts

## Details

Branch hive/t-2026-12-07-cettapack-sc-p3a-certificates in wt/p3a, from P2H's branch at 916651e (P2H passed review but is not merged; main is still f21d9f5). Design: docs/p3a-certificates.md. Evidence: evidence/p3a-2026-12-07/ (README.md: builds, commands, hashes, the sanity-gate ledger). Commits: 1aff730 (emitter, t_cert witness harness, replayer, vacuous scope, gen_lazy dedup), f93a1be and dd31cae (router wiring), dfe6d49, 51b6973, 2f3868c and 64887d1 (scripts, profiling, the replayer's final form), 63ddb96, 354c332 and 39aef57 (analysis scripts, docs), 1346404 (emitter log parsing, see acceptance 1). The suite and 1a runs used router code 64887d1 (their logs say 64887d1 and 39aef57; the commits in between touch no file on the router path). Fixtures and flags off ran at 1346404.

### What was built (order items 1-5)

| item | where | what it does |
|---|---|---|
| 1 certificate schema | docs/p3a-certificates.md section 1; bench/sc1/cert/p3a_emit.py, t_cert.c | Per pack: signature (static key components kb, exporter, kernel, tvlib, deny, chainer, decl; dyn; sig; binders = every query form), sig_hash, contract, weight, context, every registry row and fold used with its scope, pack scope (meet; **vacuous** for an empty pack), metric "bit-exact float64", eps 0, residual (replay program, printed output) and dependency hashes (kb.dag, kb.map, decl.json, manifest.json, registry, override, tv_formulas.metta). Per answer: query, root, answer index and the query's root list, the demand sub-DAG in evaluation order (op, children in order, constants, the kernel's value as exact hex, empty flag, label class, rule ID = registry row, scope, side conditions, P9 fold-order witness), the certified TV, the kernel's served value and the chainer's printed value, self hash. The kernel-side witness comes from t_cert.c, which compiles the in-process kernel source of the image's own build (sha 40a16c29) and prints every evaluated node |
| 2 replayer | bench/sc1/cert/p3a_replay.py | Standard library only. Checks in a fixed order, each with its own reason: SCHEMA_INVALID, SELF_HASH_MISMATCH, SIG_HASH_MISMATCH, DEP_HASH_MISMATCH, RESIDUAL_MISMATCH, METRIC_INVALID, RULE_ID_MISMATCH, SCOPE_VIOLATION, DAG_MISMATCH, FOLD_ORDER, SIDE_CONDITION_MISSING, SIDE_CONDITION_FALSE, EMPTY_CHILD, TV_MISMATCH, ANSWER_LIST_MISMATCH, CONTEXT_MISSING. Every op maps to tv_formulas.metta lines (sha 47cc63d8; table in the design doc). A permuted fold order is rejected whether or not the value changes. P9 folds must follow the order rule from the certified data alone; every fold must have the DAG's child order. The P9 order-free property is proven anew |
| 3 wiring | bench/sc1/accept/accept_p2f.sh (P3A_CERT, default on with P2F_EDIT=1; P3A_TCERT names t_cert) | In vcommit (background, nice 19), after the plain run's EQ, P2H's re-derivation and the P2G rebuild, and before put: emit plus replay in the router context. A rejection or an emitter failure is handled like a verification DIFF: the replay and the key are dropped, and the log says P3A_CERT_REJECT with the reason. Nothing on the answer path waits for it. P3A_CERT=0 gives P2H's router |
| 4 gen_lazy dedup | bench/sc1/lazy/gen_lazy.py (the snapshot branch: list(dict.fromkeys(..))) | The proof-fact index is a set, also with snapshot keys |
| 5 slowest step | bench/sc1/cert/p3a_profile.py | See "Slowest step" below |

### Acceptance 1: every native answer accepted, bit-exact

| set | answers | accepted | bit-exact to the kernel's served value | bit-exact to the chainer | evidence |
|---|---|---|---|---|---|
| suite ids served natively (acceptance run e2e_rep1, p2e_served.py) | 56 ids, 58 answers in 29 packs | 56/56 | 56/56 (the capture's kernel list) | 56/56 (the capture's chainer answers; the router served each query because they were equal) | served/e2e_rep1.certs_reemit.tsv, reemit.out |
| w1 (S2's 15 native answers) | 15 rows, 13 distinct answers | 15/15 | 15/15 (t_cert) | 15/15 (printed in the 1a plain run) | w134/answers.tsv |
| w3 (s0_w3_benchgen) | 3 | 3/3 | 3/3 | 3/3 (bench/s2/eq/timing/w3_chainer_answers.txt) | w134/answers.tsv |
| w4 (s1_w4, sha 45a0711a) | 20 | 20/20 | 20/20 | 20/20 (S1's kernel2 answers, found bit-exact to the chainer in S1 3/3; the chainer stdout was kept only as a sha256) | w134/answers.tsv |
| brag accepted? (r1u.dag) | 6 | 6/6 | 6/6 (t_cert on r1u.dag; also pln_kernel3's k3.txt) | 6/6 (bench/s2/eq/f2/ch.txt) | brag/ |

Notes:
- Suite: the router certified and accepted 39/39 verified packs during the run (P3A_CERT lines in acceptance/e2e_rep1.key.log; forward_incremental_base_rates fails its cold structural check before verification, as before P3A). When the run was checked, 5 served ids lacked the attached chainer value. Their kernel value was attached and equal, and the replay accepted. The emitter read the router's closedq/openq logs line by line, so a statement printed over several lines lost its SERVE decision. Fixed in 1346404. The certificates were then re-emitted from the run's own artifacts: the cache entry, the capture, the printed output, and the replay file and router records, snapshotted right after the run. They are identical to the router's apart from the added chainer values (39/39; served/reemit.out), and 56/56 ids pass.
- Breadth: every answer of the 40 suite packs (132 answers, native or not) was also certified and accepted (allanswers/allans.out).
- w1: S2 counted 15 native answers. machine_failure_inversion's two Or answers appear twice in S2's cmp.log (RAW and WITH proof forms). Today's DAG has one root per query, and the chainer prints one answer per query, so the 15 rows are 13 distinct answers (w134/dups.txt). Certified per pack were 3+3+4+1+2+1+1 answers.
- brag: each V node's two base-rate constants are certified by their folds, recomputed from leaves. Fold a is the 10 observation facts in KB order. Fold b is the signal fact, then one modus-ponens child per observation through signalRule_X's CTV, by strength high to low, in P2H's trace-fitted order. The replayer recomputes the MP children (0.8, 0.8999999997518513) and (0.1, 0.8999999995588468) and both folds bit for bit. It also finds 5 of the 6 b folds not order-free, as P2H did, so there the certified order carries the bits. Fragile has only false observations and is order-free.

### Acceptance 2: seeded bad certificates (60, 100% rejected)

bench/sc1/cert/p3a_seed.py on the 62 certificates the runs produced (39 suite, 13 1a, 9 w1/w3/w4, brag), each checked in its own context. 10 seeds per kind, seed 20261207. Each seed re-hashes what it changed, as a wrong but self-consistent emitter would; the exception is the stale-signature variant, where the binding is the defect.

| kind (expected reason) | n | rejected | FOLD_ORDER | RULE_ID_MISMATCH | SCOPE_VIOLATION | SIDE_CONDITION_MISSING | SIG_HASH_MISMATCH | TV_MISMATCH |
|---|---|---|---|---|---|---|---|---|
| TV off by 1 ulp (answer s/c, or an interior node's value) | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 10 |
| wrong rule ID (same op or another op) | 10 | 10 | 0 | 10 | 0 | 0 | 0 | 0 |
| missing side condition | 10 | 10 | 0 | 0 | 0 | 10 | 0 | 0 |
| permuted fold order (9 of 10 keep the value bit-identical) | 10 | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| signature hash mismatch (stale sig_hash, answer bound to another pack, re-hashed signature that no longer matches the key) | 10 | 10 | 0 | 0 | 0 | 0 | 10 | 0 |
| scope violation (rule, answer, pack scope widened to any; an empty pack's vacuous widened to any) | 10 | 10 | 0 | 0 | 10 | 0 | 0 | 0 |

60/60 rejected, 60/60 with the matching reason; null control 62/62 accepted (seeds/confusion.md, seeds.tsv, seed_certs.tgz). The order rule on its own (order_rule/order_rule.tsv): every P9 fold among the certificates was permuted, every adjacent swap and the reversal (174 permutations: brag 126, the py_acceptance packs 42, base_rate_cache and implication_inversion 6). Of these, 166 keep the folded value bit-identical. All 174 were rejected with FOLD_ORDER both in full context and in --standalone mode, which uses the certified data only and no DAG. The production router pilot (pilot/pilot2.key.log) used P3A_FORCE_BADCERT to move one answer by 1 ulp after emitting. The router logged P3A_CERT_REJECT TV_MISMATCH, dropped the replay and the key, and served the file from the chainer (FINAL state=chainer).

### Acceptance 3: Vs per workload, and the answer path

Vs is the replay of the certificate as the background job runs it: process wall time with Python start included, at nice 19 (vs/vs.md).

| workloads | Vs (replay) | chainer (median plain round) | Vs / chainer |
|---|---|---|---|
| 39 suite programs | 22-40 ms (median 25) | 94 ms - 13.0 s (median 905 ms) | max 0.27 (direct_compound_fact, module_boundaries: 25 vs 94 ms) |
| 13 1a programs (w1, w2, w3) | 23-31 ms | 476 ms - 61.0 s | max 0.055 |
| w4 (s1_w4, 3220 certified nodes) | 94 ms (replayer's own 60 ms) | 1292.5 s (S1 median) | 0.00007 |
| brag (r1u.dag, 156 nodes) | replayer's own 4.5 ms; with the ~25 ms process start about 30 ms (estimate, not timed as a process) | 7886 ms (S2 f2 paired median) | about 0.004 |
| all 52 run workloads | sum 1.34 s | sum 178.0 s | 0.0075; 52/52 at most the chainer |

Answer path, P3A on vs off (answerpath/; 8 suite programs x 3 repetitions, arms alternating, each a fresh cold path through the router, then 20 warm key lookups on that arm's cache):

| median over programs | P3A_CERT=0 | P3A_CERT=1 | paired difference (on - off), median (min..max) |
|---|---|---|---|
| cold path: the answer is printed (cold_wall_ms) | 1906 ms | 1949 ms | +8 ms (-129..+348), single-run noise |
| warm key lookup (t_cc cc --replay, every request of a routed file) | 1152 us | 1163 us | +43 us (-115..+183), process-spawn noise |
| background verification done, the first moment a HIT is possible (verify_done_ms) | 2100 ms | 2193 ms | +93 ms between the medians; the P3A step itself is 50-60 ms of emit and replay at nice 19 |

P3A adds no code to the answer path. The warm lookup is the same t_cc call (cert.json is not read), and the cold answer is printed before the background job starts the certificate. The only delay is to the first HIT, by the background check's 50-60 ms. While answerpath was running I ran one untimed 40-pack emit/replay sweep, a few seconds of CPU that hit both arms alike.

### Acceptance 4: suite and 1a RUNS=3, flags off, joint tests

Suite (acceptance/e2e_rep1.*, served_run.sh, sequential under the bench lock, P2F_EDIT=1 with P2H and P3A on):

| gates PASS | floor | served (kernel-exact) | served outside kernel-exact | routed files | routed sum | all 40 | VIOLATION | gen_lazy_inc identity | P2H_VERIFY | P3A |
|---|---|---|---|---|---|---|---|---|---|---|
| 40/40 (120/120 rounds) | 1.00x | **56/91** | **0** | 30 | 2.39x | 1.94x | 0 | 40/40 SAME | 39/39 OK | 39/39 ACCEPT |

1a (acceptance/acc_rep1.*): 13 programs, gates PASS 13/13 (39/39 rounds), floor 1.00x, sum of medians 3.19x (P2H 3.14x). FB gate PASS 11/11 (2 chainer-only NA). TV-EQ: every compare equal. Proof check: 19 match, 0 miss. gen_lazy_inc identity SAME 12/12. P2H_VERIFY OK 13/13, P3A ACCEPT 13/13.

Flags off (flagsoff/): this tree's accept_p2f.sh with P2F_EDIT unset (so P2H and P3A are off) against main f21d9f5's, cold path, 5 programs, P2H's method. In addition, any P3A output or cert.json is now forbidden. **5/5 SAME** with both sides on this task's t_cc, and **5/5 SAME** with main on main's own t_cc (1e3e0fea) and the key normalized.

Joint tests (tests/): kernel/joint unittest OK (44 tests), kernel/joint_bounds unittest OK (9 tests).

### gen_lazy dedup (order item 4)

I reran P2H's seeded merge fixture unchanged (bench/sc1/contracts/p2h_fixtures.sh; fixtures/results.txt). Query 0's DAG Q line lists the answer node 3 times. The counting/bag pack now reports "multisets differ (kernel 3, chainer 1)", where P2H's run said kernel 9: the 3 kernel entries print 3 answers, not 9, and the multiplicity is kept. The Bool control prints the answer 3 times: 4 lines name it, against 10 in P2H's run and 2 in the plain run. MERGE_TEST 1/1 PASS, control PASS, CONTRACT_TEST 2/2 PASS, SCOPE_FIXTURE 3/3 PASS. Production exports list each answer node once per query, so no production file changes. Flags off is 5/5 SAME in both variants, and gen_lazy_inc identity is SAME 40/40 and 12/12.

### Empty packs (P2H review nit 2)

empty_pack/empty_pack.out uses brag's program, whose export is empty. With this branch's t_cc the declaration says scope vacuous (scope_by empty-pack); --use open is REFUSED (scope:vacuous:empty-pack) and --use closed is accepted. With P2H's t_cc the same pack says scope any, and the open lookup was a HIT. Its certificate is accepted in the closed context and rejected in the open one (SCOPE_VIOLATION). The census (census/) accepts vacuous only for empty packs: 5 vacuous packs, all empty. Its one failure is the P2H-built empty pack kept as the negative control (any on an empty pack). Non-empty packs keep P2H's scopes, keys and load decisions.

### Independence check (independence/)

bench/sc1/cert/p3a_independence.py:

- Static imports are hashlib, json, os, struct, sys and time, all standard library, with no dynamic loading.
- A real replay under an audit hook opened only the certificate, the entry's kb.dag, kb.map, decl.json and manifest.json, the registry, tv_formulas.metta and the replay file. Nothing under bench/s1/kernel/, no exporter, no p2h_decl.py or sigcache.py was opened or compiled, and no module came from outside the Python installation.
- Copy check, by shared source lines (normalized, 20 characters or more) and token 8-shingles, with comments and strings removed. The replayer shares 0 lines with pln_kernel3.c, tvf3.h, tvi3.h, the in-process cettapack_pln.c and cettapack_tvf3.h, export_kb3.py, p2h_decl.py, sigcache.py, cpx_exp.c and cpx_cache.c.
- Shared 8-shingles: 0 with pln_kernel3.c, tvi3.h, cettapack_pln.c and cpx_cache.c. With tvf3.h and cettapack_tvf3.h, 41 each, all arithmetic sub-expressions whose identifiers are tv_formulas.metta's own variable names (for example "( p * sa ) / ( q * q"). With cpx_exp.c, 43, same kind. With export_kb3.py, 95: 80 MeTTa arithmetic, 15 Python boilerplate. With p2h_decl.py, 33: 8 MeTTa, 16 boilerplate, 9 registry-format field accesses. With sigcache.py, 9: 4 MeTTa, 5 boilerplate.
- Unclassified ("other") shingles: 0.

During development the check did find two pieces I had written too close to existing code. The order-free proof's exactness test used the exporter's Fraction formulation, and the registry row lookup mirrored p2h_decl's loop. Both were rewritten in their own form before the acceptance runs, and the two chain launches made before that were stopped early (logs/chain.log).

### Slowest step and its replacement

profile/ holds per-entry phases for 60 certificates, 3 repetitions each (the suite and 1a packs and the w1/w3/w4 packs), plus import_cost.out.

- Of 3.20 s of emit and replay wall time (sum of medians), the checking itself takes about 0.33 s. That covers t_cert, building the records, hashing, loading, self hashes, signature and dependency hashes, rules and scope, DAG binding and recomputation.
- The rest is process start-up. A bare python3 takes 9.5 ms. The imports bring the replayer to 18.8 ms and the emitter to 22.1 ms. Loading and compiling the module as a script brings them to 24.7 and 25.3 ms.
- For a suite pack, then, about 24 of the ~23-25 ms per process are start-up, against 1-3 ms of work.
- The slowest step is therefore the interpreter start, the imports and the module compile, paid twice per pack.
- Replacement (proposed, not built): one long-lived checker process per router, with the replayer's modules imported once, that takes certificate paths over a pipe. check() is already a pure function of the certificate and the context files. The emitter likewise. This removes about 45 ms per pack. A cheap step in that direction is to move both into modules behind a three-line launcher, so the bytecode is cached (about 6 ms each).
- On the largest pack (w4, 3220 nodes) the work dominates: emit build 38 ms, emit write+hash 24 ms, replay self hashes 22 ms, recompute 20 ms, DAG binding 16 ms. The self hash re-serializes the whole certificate to canonical JSON. The replacement there is to hash the stored canonical bytes of each answer record directly, in one pass over the file.
- An earlier slowest step was the emitter's scan of the program for the KB order of facts (0.99 s of 1.07 s on w4). It now runs only for packs with a P9 fold, which brought w4's emit to about 90 ms. The proposed replacement is for the exporter to record each fold member's fact index in kb.map.

### No note-derived content

The diff is code (the replayer, emitter, witness harness, scripts), a design doc, logs, counts, hashes and certificates. The certificates hold statements of public PeTTaChainer suite and S1/S2 workload programs. Nothing comes from Ben's notes (scratch/ben-notes was not read); the evidence holds no .metta file.

### Limits

- The emitter is the kernel side and is trusted for nothing. Trust rests on the replayer, the binding to the pack's files and the bit-exact comparison with the chainer's printed values.
- The hashes bind without keys. Someone who rewrites a certificate and every hash defeats the self hashes. The DAG, manifest and dependency checks against the actual files still apply in the router context, and every seed in acceptance 2 was re-hashed except where the hash was the point.
- Folds of And, Or, the existential Or, revision and max confidence are bound to the order of the pack's own DAG, the exporter's order. No order rule independent of the exporter exists for them. Without the DAG (--standalone) a permutation of such a fold is not detectable. That mode therefore exits 3 with ACCEPT_STANDALONE, and the router never uses it. P9 folds and baked base-rate folds are also checked by their order rule from the certified data alone.
- X (max confidence) is replayed as the DAG op's semantics: the first child with strictly greater confidence wins. I did not derive it line by line from the chainer's dominance code. The evidence that it matches is the chainer's printed values on served answers.
- Non-native answers whose sub-DAG the kernel never evaluated cannot be certified yet. An example is a query below an inversion the kernel finds inconsistent in the chainer-only w2 pack: the emitter stops with a missing witness. The router certifies native answers only (--answers native), and all 132 answers of the 40 suite packs certify, so this does not reach the router. The fix: t_cert forces the evaluation of every node, and the replayer accepts a certified-empty inversion without its premise's value. Note that a native answer whose sub-DAG holds such a node would make emit fail, and the key would be dropped (the safe direction); this did not occur.
- The suite was run once (RUNS=3), served 56/91, and was not rerun.
- w4's chainer reference is S1's kernel2 answers, which S1 found bit-exact to the chainer. brag's reference is S2's ch.txt, and its order record is P2H's trace-fitted one.
- The quantum soundness fixtures (plan Phase 3 c) were not part of this order.
- Evidence of edits after the runs: 1346404 (emitter log parsing) came after the suite and 1a runs. The re-emitted suite certificates and the fixtures and flags-off runs used it.

### Push

git fetch --prune origin showed that P2H had been merged into origin/main (1048a41, PR #38) while this task ran. Its tree is identical to this branch's base (git diff 916651e 1048a41 is empty). I merged origin/main into the branch (merge 4819ccc). The merge changed no file (git diff e288445 4819ccc is empty), so every check above applies to the merged tree as run, and nothing needed rerunning. origin/main is now an ancestor of the branch. git push -u origin hive/t-2026-12-07-cettapack-sc-p3a-certificates failed with "could not read Username for 'https://github.com'": this host has no GitHub credentials. The order says no push is needed; the branch is committed locally in wt/p3a.
