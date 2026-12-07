# P3B: complete certificates (coverage, required references), a long-lived checker, and the soundness fixtures

Task t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures (revised plan, Phase 3 (c) and the P3A review's findings 1-2).
Branch hive/t-2026-12-07-cettapack-sc-p3b-cert-coverage-fixtures, from P3A's branch at c72bc56 (P3A passed review but is
not merged; origin/main is 1048a41 = P2H). Evidence: evidence/p3b-2026-12-07/ (README.md, RESULT.md).
P3A's design (docs/p3a-certificates.md) still holds; this document lists what changed.

## 1. Coverage: every natively served query is certified (review finding 1)

P3A's replayer checked every answer present in the certificate, but nothing required an answer to be present. Now the
replayer (bench/sc1/cert/p3a_replay.py, still standard library only) decides itself which queries the pack serves
natively, from the residual replay file, the program the router stores and serves (its sha256 is the certificate's
residual, so the file is bound to the certificate):

- it reads the replay file with its own s-expression reader (comments, strings, nesting; a regular-expression tokenizer
  that skips comments and strings and parses only the forms that start a native call) and collects every call
  (pln-qi STEPS KB NK PAT STMT PS) and (pln-qi-eff RQ G LAST EFFS STEPS KB NK PAT STMT PS) with a concrete NK (the
  definitions of these functions have the variable $nk there); these two are the router's native call forms
  (pln-qo, pln-qraw and pln-qi-full-fallback are chainer calls);
- each call is bound to a DAG query through kb.map (Q qi NK STMT; the statement compared after the same reader's
  rendering); a call whose NK is not in the pack, or whose statement binds no single query, is COVERAGE_MISSING;
- for every such query, every root of its DAG Q line must have a certified record; a missing one is COVERAGE_MISSING.
  (A query whose Q line has no roots has no native answer: at run time pln-qi falls back to the chainer.)

The router runs of this task used the first version of the reader (22aaa93: a character loop over the whole file). It
found the same 149 native calls in all 91 replay files of the suite and 1a runs as the current one, but took 254 ms on
w3's 1.7 MB replay file (29 ms for all 91 files now, against 488 ms); the current reader was committed after the runs,
and every router certificate was re-checked with both versions (RESULT.md).

The list never comes from the certificate or from anything the emitter writes. The full context needs either
--replay (coverage from the replay file; the router passes it) or --coverage all (every DAG query: the w1/w3/w4 and brag
packs, which have no router replay file); with neither, the verdict is CONTEXT_MISSING. The check runs after the DAG
binding and before the recomputation. --standalone (never an acceptance) skips it.

## 2. References are required (review finding 2)

Every non-empty certified answer must carry both references, served (what the router printed from the kernel: the
capture's kernel list) and chainer (the chainer's value: the capture's chainer answers, for a query the router served
because they were equal). A missing one is REFERENCE_MISSING. This is the replayer's default in the full context;
--refs none (diagnostics) and --refs served (packs with no chainer reference, e.g. w2) exist, and the router passes
neither. P3A's emitter fix (1346404, statements printed over several lines) is what makes the chainer values present
in the router; the run shows 0 certificates without both references (RESULT.md).

The packs served outside the router now carry both references too, emitted with p3a_emit.py --refs FILE (chainer
values per query) and --served-witness 1 (served = the in-process kernel's own answer list, t_cert's R lines):
w1 (bench/sc1/cert/p3b_w134.py: the chainer's printed TV for the statement in the 1a plain run; for the second answer of
an implication query, the second STV of the printed CTV), w3 (w3_chainer_answers.txt), w4 (S1's kernel2 answers,
bit-exact to the chainer in S1 3/3), brag (bench/sc1/cert/p3b_brag.py: served = pln_kernel3's k3.txt, chainer = ch.txt).

## 3. The long-lived checker (order item 3)

P3A's profile put the slowest step in process start: about 25 ms per Python process (interpreter, imports, compiling
the module) against 1-3 ms of work, twice per pack. bench/sc1/cert/p3b_checkd.py is a persistent process that pays this
once. Two of them run, as separate processes: the checker (mode replay: imports p3a_replay and calls p3a_replay.run,
the function the command line calls, with the same arguments) and the emitter (mode emit: p3a_emit.emit). The checker
process never imports the emitter or anything outside the standard library and p3a_replay (CHECKD_MODULES probe in the
evidence); every request re-reads the certificate and its context files, and nothing but imported code is kept
between requests.

Protocol: DIR/MODE/req.fifo takes one line per request, 'REQFILE RESPFIFO'; REQFILE holds the arguments one per line;
the daemon writes the verdict line to RESPFIFO. In accept_p2f.sh, ckd_call sends the request with shell built-ins
(printf, read; one mkfifo per program) and appends via=checkd to the logged line, or runs the command line itself
(via=process) when no daemon is there. P3B_CHECKD=1 is the default whenever P3A_CERT is on; P3B_CHECKD=0 gives P3A's
fresh processes. e2e_run.sh (the suite: one accept_p2f.sh call per program) starts the daemons once and passes
P3B_CHECKD_DIR; a lone accept_p2f.sh starts its own and stops them at exit. With P2F_EDIT unset nothing of this runs.

## 4. Soundness fixtures (plan Phase 3 (c))

fixtures/p3b_quantum/: plain MeTTa over integer amplitudes, run by the image's cetta. qlib.metta enumerates the paths of
a circuit nondeterministically (unnormalized H: |0> -> |0>+|1>, |1> -> |0>-|1>; X, Z, CX) and computes exact
probability numerators by the signed sum of the paths per basis state; each fixture prints the raw weighted
configurations and the exact numbers. bench/sc1/contracts/p3b_qfixtures.py runs them and puts each candidate residual
through P2H's checks: the residual's rewrites are written as a DAG in P2H's line format over a fixture registry
(fixtures/p3b_quantum/registry.txt, P2H's format: rule rows with kind and scope), p2h_decl.derive gives the
declaration (contract, weight, scope = meet, observation), p2h_decl.covers is the load check, and p2h_decl.merge /
dedup are the merge-legality checks. p2h_decl.py gained a third weight domain, signed (integer amplitudes), and merge():
bool combines by or (dedup), counting by + with every weight >= 0, signed by + (paths interfere). No PLN pack declares
signed; t_cc's C derivation does not know it, so a PLN pack declaring it would fail P2H_VERIFY and be dropped.

| fixture | cases | check |
|---|---|---|
| two Hadamards | H1 coherent: signed merge of the 4 paths -> (4,0)/4; H2 measured: counting merge of the probability configurations -> (2,2)/4; H3 dedup on the coherent paths refused (it would serve (2,2), the measured answer); H4 the coherent pack declared counting refused (negative weight) | merge legality |
| clean / dirty ancilla | A1 drop CX(a->d) with a clean ancilla (closed use) accepted; A2 the same rewrite with the ancilla supplied by the caller (open use) refused: scope closed; A3 control: CX;CX = I (scope any) accepted with the dirty ancilla | scope |
| Bell / product of marginals | B1 marginal readout: the projection accepted (marginals equal); B2 joint distribution required: refused, it would serve (1,1,1,1) for (2,0,0,2) | contract / observation |
| Godel | G1 compile with a measurement: readout-only rewrite drop U (U = ZXZX = -I) accepted; G2 compile without a measurement: the compiler's first candidate (drop U) refused, the exact rewrite U = -I accepted; G3 reuse of G1's rewrite under coherent control refused, it would serve (4,0) for (0,4) | scope (observation) |

Each refused case records what the refused pass would have served, and --disable-checks reruns the fixtures with
covers/merge/dedup accepting everything: then 6 of the 13 cases fail with wrong numbers, so each targeted check is what
makes its case pass. The partial-stream fallback fixture is bench/sc1/lazy/sp_fixture.sh (v3.2), rerun on this image.

## 5. w2 (order item 5): not certifiable; what is missing

t_cert.c --all evaluates every node after the queries (R lines unchanged), and p3a_emit.py --tcert-all 1 uses it, so
nodes the kernel skips get a witness. bench/sc1/cert/p3b_w2.py then certifies the kernel's full-closure w2 answers
(--coverage all, --refs served: the router serves no w2 query natively and its chainer reference is budget-dependent).
With the router's semantics the replayer rejects at the first X over an empty child. With --empty-proofs skip (a
diagnostic option: an empty child of X or R is no proof and is skipped; an inconsistent V/W inversion needs no premise;
default and router: reject) 5 of 14 answers certify. The other 9 depend on a node the kernel evaluates over an empty
child: M, C or W over an inversion it found inconsistent, where the kernel's ev() uses the empty node's stored TV
instead of producing no proof, and an X whose children are all empty, to which the kernel gives (0, 0). Certifying w2
needs the kernel (or the exporter) to propagate emptiness through M, C, V, W and U, and an empty X/R when all its proofs
are empty; that is a kernel change, outside this order.
