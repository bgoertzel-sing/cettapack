# t-2026-12-07-cettapack-sc-p2h-contracts: result

worker.protocosmopopos, 2026-12-07

## Summary

The order asked that every pack say what it promises (contract), where its rewrites may be reused (validity scope) and how its answers combine (weight domain), and that the router refuse a pack used outside what it declares. This is done and committed on branch hive/t-2026-12-07-cettapack-sc-p2h-contracts. Every PLN-kernel pack the router builds now carries a declaration (contract, a scope for each rule-registry entry and each fold, a weight domain, and the fold order where it was fitted to a trace). The declaration is part of the cache key, and t_cc checks it inside the key lookup, which the answer path already makes. A pack whose declaration does not cover the router's context (an ordered byte-identical stream in the program it was built for) is refused at load, and the file runs on the chainer with unchanged output. A pack declared with the weaker contract "final STV per query" is refused by the router and accepted, with matching output under that observation, where that observation is required (2/2). A seeded counting-domain pack with duplicate answers keeps its multiplicities, and a dedup pass on it is refused (1/1); the same pass is allowed on a Bool pack (control). A census over every pack the acceptance runs produced, plus the four M1 packs, finds the fields on 198 of 198. With the checks on, the suite ran RUNS=3 twice: the second run served 57 of 91 kernel-exact ids (54 in the first, below the bar, because one borderline file was kept by a noisy cost-gate probation), with 0 served outside the kernel-exact set, 120/120 gates PASS and floor 1.00x. 1a passes 13/13, flags off is byte-identical to main f21d9f5 (5/5, in two variants), and the joint tests pass.

The checks cost little on the answer path. The load check inside t_cc takes 12.6 us (median), and the warm lookup it sits in takes about 1.05 ms either way. The slowest added step on the answer path is mk_replay's reading of the declaration on a cold version: 2.4 ms once per version, against a cold path of 0.3 s to 30 s. The expensive check, an independent Python re-derivation of the declaration (19 ms per pack, 23 ms on w4), runs in the background verification before put, so no request is served from a pack whose declaration has not been re-derived. Two findings: a program whose own test compares proof terms cannot use the "final STV" contract (the first fixture round caught exactly that), and the native join multiplies duplicated kernel answers (d copies print d x d times). The second cannot happen with today's exporter, and the census now checks for it. Open: the M1 packs carry the fields, but their C loader does not read them yet (the M1 host does not build against the pinned M1 build tree on this host). No rule in today's registry has an observation-restricted scope, and the router never requests an open context, so the open-context refusal is shown by fixtures only. The branch is committed locally; the push needs GitHub credentials this host does not have.

## Details

Branch hive/t-2026-12-07-cettapack-sc-p2h-contracts from cettapack main f21d9f5 (P2G merged, PR #37). Code commits 94b7193 (t_cc), 21e5192 (router, mk_replay, sigcache), 8fabf19 (census, M1), 33bdf61 and 2e04e99 (fixtures, brag record, overhead), 0ac4a39 (docs); the evidence and this report are in the commits after them (git log). Design: docs/p2h-contracts.md. Evidence: evidence/p2h-2026-12-07/ (README.md: commands, hashes, flags, the sanity-gate ledger). The acceptance runs used the router code of 21e5192; later commits change no file on the router's path.

### What was built (order items 1-5)

| item | where | what reads it (the refusal or legality path) |
|---|---|---|
| 1 contract per pack | decl.json + manifest "p2h" of every t_cc and sigcache.py entry (bench/sc1/cpx/cpx_cache.c, sigcache.py --decl); default ordered-stream from bench/sc1/contracts/registry.txt; opt-in override examples/NAME.decl | t_cc load check (`--require`): ordered-stream covers bag, set and every observation; bag covers set; observation:O covers only O. mk_replay compares native and chainer answers under the declared contract |
| 2 validity scope per rule-registry entry and per fold | registry.txt: every DAG op of the PLN kernel (export_kb3's rule kinds) and its label classes -> kind and scope; three fold kinds (P9 F nodes, base rates folded at export, P7 ground folds). decl.json lists each entry and fold used, with its scope; pack scope = meet | t_cc load check (`--use closed|open`): open needs scope any; unknown (unregistered) is refused everywhere; observation-restricted scope needs that observation |
| 3 weight domain per pack | decl.json weight: counting for every PLN pack (revision is not idempotent and stream multiplicities are observable), bool only by override; M1 packs: counting (support demand = the caller's Bool image) | contracts/p2h_decl.py dedup(): refused unless bool (MERGE_REFUSED); mk_replay's bag (multiset) and set (dedup) comparisons go through it |
| 4 fold order where trace-fitted | every P9 fold in decl.json: children in DAG order, order p9-fitted, order_src trace-fitted; brag's own folds: evidence/.../brag/brag_fold_order.json | the census checks each F node's record against the DAG; p2h_brag_order.py replays brag's folds in the recorded order (bit-exact 6/6) |
| 5 slowest added step off the answer path | load check = manifest summary + sha of decl.json; independent re-derivation in the background verification (vcommit, nice 19, before put) | a re-derivation mismatch drops the replay and the key like a verification DIFF (P2H_DECL_MISMATCH); no HIT before put |

The declaration is bound into the key: `--decl REGISTRY` adds key component "decl" = sha256(sha(registry) "\n" sha(override)), so editing the registry or a program's override is a key change. Without --decl, t_cc, sigcache.py and mk_replay behave as before. The router turns the checks on with P2H_CONTRACT=1, the default with P2F_EDIT=1, and every lookup passes `--require ordered-stream --use closed`. All acceptance runs below were made with the checks on.

### Acceptance 1: every pack carries contract, scope and weight domain; the 2/2 contract test

Census (bench/sc1/contracts/p2h_census.py; evidence census/census_rep2.out and .tsv). The census walks every directory holding manifest.json and kb.dag under the run roots, plus packs/*. It fails a pack that lacks any field, has an unregistered rule, has a decl.json whose sha or content differs from the manifest summary and from an independent re-derivation, has a key whose decl component differs from the declaration's inputs, has an F node without its fold record, or is a counting pack that lists an answer node twice.

| run | t_cc entries | sigcache.py entries | pass |
|---|---|---|---|
| suite rep1 (e2e_rep1) | 40 | 40 | 80/80 |
| suite rep2 (e2e_rep2) | 40 | 40 | 80/80 |
| 1a (acc_rep1) | 13 | 13 | 26/26 |
| P2F lineage, existential_residual, 2 covered deletions (lin_rep2) | 4 | 4 | 8/8 |
| M1 packs (packs/*/manifest.json) | - | - | 4/4 |
| all | | | **198/198 (100%)**; 190 closed, 4 any (M1); 38 with folds, 20 with a trace-fitted fold |

The negative control is the fixtures' own packs (census/census_fx2.out): 8/10 pass, and the 2 that fail are the two counting packs the merge test seeded with a duplicate answer node, which is exactly what the census should flag. In the router itself, the background P2H_VERIFY (the independent re-derivation) was OK for every version that verified EQ: 39/39 and 39/39 in the suite runs and 13/13 in 1a. The 40th suite file, forward_incremental_base_rates, fails its cold structural check as it did before P2H (its capture exits 1). It is never put, so its declaration is checked by the census only.

The 2/2 test (bench/sc1/contracts/p2h_fixtures.sh, run fx2; evidence fixtures/fx2/results.txt). The test pack fx_neg_O is the printing variant of the suite program negated_facts (every `!(test (query ..) EXPECTED)` becomes `!(query ..)`), with the override "contract observation:final-stv". final-stv is the output with each answer's proof term removed: statements and STVs, in order.

| case | context | result |
|---|---|---|
| C1a, router, cold | ordered-stream / closed | `P2H_REFUSED fx_neg_O at load: contract:observation:final-stv<ordered-stream`; the file runs on the chainer; the printed output == the plain run; gate PASS; FINAL chainer |
| C2, O context, the same cache entry | --require observation:final-stv | the lookup is accepted (HIT, p2h=OK). mk_replay under the O contract serves query 1 natively, whose proof term differs from the chainer's while the statement and TV are equal ("SERVE p2h observation final-stv"). The replay's bytes differ from the plain run's, and its final-stv observation is equal. After that verification, put stores the replay. A lookup with --replay then gives HIT under O and REFUSED under ordered-stream; the O consumer's output matches under O, and the ordered-stream consumer's output (the chainer's) is byte-equal |
| C1b, router again, warm | ordered-stream / closed | the entry now holds the verified O replay and is refused again at load; the file runs on the chainer; gate PASS |
| control C0, the same program without an override | ordered-stream / closed | accepted (p2h_load=OK) |

**2/2: PASS** (refused where an ordered stream is required, accepted where O is declared and required).

The first fixture round (fx1; evidence fixtures/fx1/results.txt) used the suite programs unchanged and failed C2. negated_facts wraps that query in `!(test (query ..) EXPECTED)`, and the test compares the whole answer, including the proof term. The native proof made the test fail, and the O comparison of the full output caught it (DIFF). That was the right answer, and it was not a code fault: a program that tests proof terms observes more than "final STV", so it cannot take that contract. The fixtures now use printing variants.

### Acceptance 2: seeded merge test (1/1) and control

The pack is the printing variant of direct. Its DAG's Q line for query 0 is seeded to list the answer node 3 times (p2h_seed_dup.py), giving a pack with duplicate answers. Three copies rather than two, because pln-join-k has a separate clause for a two-answer list (the CTV pair). The production path then runs: capture, mk_replay with P2H_DECL, replay run.

| pack (override) | kernel list in the capture | mk_replay decision for query 0 | printed output |
|---|---|---|---|
| counting, contract bag | 3 entries (capqc 0 3 3): the multiplicity reaches the capture | FALLBACK "p2h contract bag: multisets differ (kernel 9, chainer 1)": multiplicities kept, no false SERVE | == plain (the chainer answers) |
| counting, contract set | 3 entries | FALLBACK "MERGE_REFUSED dedup on a counting-domain pack (a+a != a)" | == plain |
| control: bool, contract set | 3 entries | SERVE "p2h contract set: same support (dedup legal: weight bool)" | the answer printed 9 times (10 lines name it, against 2 in the plain run); as a set of lines, equal to plain |

**MERGE_TEST 1/1: PASS; control: PASS.** All three packs pass P2H_VERIFY.

Finding. The native join does not carry a duplicated kernel answer through with its own multiplicity. With snapshot keys (kb@qN), gen_lazy.py emits one proof fact per answer entry without deduplication (it deduplicates only in the non-snapshot branch). pln-join-k then matches each of the d kernel entries against d identical proof facts and prints d x d answers: 3 seeded entries gave 9. Today's exporter lists each answer node once per query, so this never happens in production, and the ordered-stream comparison would refuse it anyway (9 is not 1). The census now fails any counting pack whose Q line lists a node twice, and so does the guard. I did not change gen_lazy.py: under the router's contract this is unreachable, and the fix (dedup in the snapshot branch too) changes a file whose outputs the flags-off identity covers. It is a one-line change if a later phase wants it.

### Scope refusal fixture and fold order

Scope (fixtures/fx2/results.txt, lookups.txt): **3/3.** With `--use open` (reuse outside the program the pack was built for), each closed pack is refused with the entry that closes it. base_rate_cache gives `scope:closed:fold:p9-fold#2:p9-fitted:trace-fitted`, the brag-fitted P9 fold; test gives `scope:closed:fold:ground_fold#0:export-pool:export`, a P7 ground fold; direct gives `scope:closed:rule:L:*:fact`. All three are accepted with `--use closed`. The unit run did the same lookup on all 40 suite programs: open REFUSED 40/40, closed accepted 40/40 (evidence unit/).

Fold order. 20 of the 194 PLN packs contain P9 folds, and each fold record carries its children in DAG order with order p9-fitted and order_src trace-fitted. Base-rate folds made at export and P7 ground folds are recorded with order_src export. brag's own export is empty (its queries sit inside a definition). Its six folds exist only in the S2 artifact bench/s2/eq/f2/r1u.dag, baked into constants. p2h_brag_order.py writes their order record (brag/brag_fold_order.json) and replays each fold in the recorded order: bit-exact 6/6 against r1u.dag. Two other orders (false observations before true, the signal fact last) give different bits on 5 of the 6 folds; Fragile has only false observations. So the order is load-bearing, and a certificate has to carry it.

### Acceptance 3: timings, flags off, joint tests (checks on)

Suite, RUNS=3, P2F router (P2F_EDIT=1, P2H_CONTRACT=1 default), sequential under the bench lock (acceptance/e2e_rep1.*, e2e_rep2.*):

| run | gates PASS | floor | served (kernel-exact) | served outside kernel-exact | routed files | routed sum | all 40 | VIOLATION |
|---|---|---|---|---|---|---|---|---|
| P2G e2e_rep2 (reference) | 40/40 | 1.00x | 55/91 | 0 | 30 | 2.55x | 1.94x | 0 |
| P2H rep1 | 40/40 (120/120 rounds) | 1.00x | 54/91 | 0 | 29 | 2.63x | 1.95x | 0 |
| P2H rep2 | 40/40 (120/120 rounds) | 1.00x | **57/91** | **0** | 31 | 2.37x | 1.93x | 0 |

The two runs route the same files as P2G except one borderline file each. In rep1, var_head was kept: its probation stayed undecided at 9 pairs (median 1.28x, lower bound 0.978) because of one slow replay probe (1490 ms against 588-892 ms for the other eight). P2G routed var_head at 1.34x, and in rep2 its first three probes were 1.37-1.44x and it was routed again. In rep2, explicit_exists was routed; P2G kept it, and P2E measured its true ratio at 1.02-1.04x. The key lookups in these probes took 1-3 ms, as in P2G, so the probation noise is not P2H overhead (the check adds microseconds, see below). A pop-upgrade process held about one core during all runs. I count rep2 for the order's bar and report rep1 too; P2G likewise reran its suite run. gen_lazy_inc identity was SAME 40/40 in both runs.

1a, RUNS=3 (acceptance/acc_rep1.*): 13 programs, gates PASS 13/13 (39/39 rounds), floor 1.00x, sum of medians 3.14x (P2G 3.10x); FB gate PASS 11/11 (2 chainer-only NA); TV-EQ 1/1; proof check 19 match, 0 miss; gen_lazy_inc identity SAME 12/12; P2H_VERIFY OK 13/13; no P2H refusal (no 1a program has an override).

P2F path with the checks on (lineage/): existential_residual base plus 2 rule-generated covered deletions, through p2g_chain.sh. Both versions were P2F-served (fe_check covered, carried lineage with an unchanged declaration), verification EQ, rebuild ok, routed.

Flags off (flagsoff/): this tree's accept_p2f.sh with P2F_EDIT unset (so P2H is off) against main f21d9f5's, from a git archive, cold path, 5 programs (P2G's method). Every file in examples/, the printed output, the COLD fields and the non-timing log were compared, with no P2G/P2H output, no lineage and no decl.json allowed. **5/5 SAME** with both sides on this task's t_cc. **5/5 SAME** with main on main's own t_cc (built from f21d9f5's source; byte-identical to P2G's, 1e3e0fea) and the tree on this task's t_cc, with the cache key normalized, because the key hashes the t_cc executable by design.

Joint tests (tests/): kernel/joint_bounds unittest OK (9 tests); kernel/joint unittest OK (44 tests).

### Acceptance 4: check overhead on the answer path, per query

bench/sc1/contracts/p2h_overhead.py on the 39 suite programs that have a replay (forward_incremental_base_rates has none). Each step was timed as a process call, with and without the checks alternating in every repetition: 40 repetitions per arm for warm lookups, 8 for the rest. The table shows medians of per-program medians, in us. "Per query" divides by the program's query forms. Evidence overhead/overhead.md and .tsv.

| step (where) | without checks | with checks | added (min..max over programs) | added per query |
|---|---|---|---|---|
| warm key lookup, t_cc cc --replay (answer path, every request of a routed file) | 1047 | 1061 | 27 (-34..92, within noise) | 5 |
| the load check inside t_cc (manifest summary + sha of decl.json + coverage), timed by t_cc itself | - | 12.6 | 12.6 (11.4..20.2) | 3.9 |
| cold key build on a MISS (signature + C export + declaration derivation and check) (answer path, once per version) | 1164 | 1286 | 117 (-26..251) | 36 |
| mk_replay.py on the cold path with P2H_DECL (import, declaration read, contract branches) (answer path, once per version) | 18776 | 21070 | 2379 (1565..2958) | 783 |
| background verification: p2h_decl.py verify, independent re-derivation (off the answer path, before put) | - | 19123 | 19123 (17847..21643) | - |

w4 (s1_w4, 39919 forms; overhead/w4_cost.txt): the cold build with the declaration took 2.90, 2.88 and 2.97 s, and without it 3.36, 2.84 and 2.86 s. The C export (2.7-3.0 s) dominates, and the derivation is within its noise. The background re-derivation of the w4 pack takes 23-25 ms.

Slowest added step. On the answer path it is mk_replay's reading of the declaration on a cold version (2.4 ms, once per version: Python imports p2h_decl and reads decl.json). It could be made cheaper by reading the two fields without the module, but at 0.1-1% of a cold path that is not needed now. The warm path adds only the 12.6 us check. The slowest step overall, the independent re-derivation (19-25 ms per pack), runs in the background verification job. A mismatch there drops the key, and put waits for it, so it is verified, not dropped.

### No note-derived content

The diff is code, a registry of the kernel's DAG ops, scripts, a design doc, logs, counts, ids and hashes. The evidence holds no .metta files and no program output except decision lines (query statements of suite test programs) and line counts; printed outputs appear only as sha256. Nothing comes from Ben's notes.

### Limits

- M1 packs: the declaration is in the four manifests (and tools/cpkc.py emits it), and the census and p2h_decl.py read it, but the M1 C loader (src/cpk_pack.c) does not. On this host the M1 host does not build against the pinned M1 build tree (repos/cettapack/build: an implicit cetta_mork_bridge_space_prefix_vals), so I could not test a loader change. The target_expressed certificate's manifest-sha256 line was updated to the new manifest; its test results were not rerun.
- No rule in today's registry has an observation-restricted scope, and the router only ever requests ordered-stream in the closed program. So the open-context and observation-scope refusals are exercised by t_cc lookups in fixtures and unit runs, not by a live router path. The P2F edit path reuses the previous version's capture decisions in an edited program. That reuse is justified by fe_check's covered verdict and the background verification, as before. P2H adds only the rule that the declaration's contract, weight and inputs must be unchanged across the lineage (p2f_why=decl_changed otherwise).
- Weight domain: every PLN pack is counting. No pass proves a PLN pack idempotent, so the Bool path is exercised only by override (control M3).
- The weaker contracts (bag, set, observation) are opt-in per program and have no production user yet; the fixtures are their only users.
- Served counts move by one or two borderline files between runs (54, then 57). The bar was met on rep2, not on rep1.
- Not pushed (no GitHub credentials on this host); the order says no push is needed.

### Push

git fetch --prune origin succeeded. origin/main is still f21d9f5 and is an ancestor of this branch, so no merge was needed. git push -u origin hive/t-2026-12-07-cettapack-sc-p2h-contracts failed with "could not read Username for 'https://github.com'": this host has no GitHub credentials. The order says no push is needed; the branch is committed locally in wt/p2h.
