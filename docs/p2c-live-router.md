# CeTTa supercompilation Phase 2C: the live 1a router serves P9, P5 and P7 natively

Hive task t-2026-12-06-cettapack-sc-p2c-live. Started from cettapack main 1217669 (P2B merged).
Branch hive/t-2026-12-06-cettapack-sc-p2c-live. Evidence: evidence/p2c-2026-12-06/ (README.md lists commands and results).

## What the live router is

The 1a router (bench/sc1/accept/accept.sh) handles one program as follows. It exports the KB with the Python exporter
(sigcache.py, export_kb3.py), renders proofs (proof_proto2.py), and generates the routed files (gen_lazy.py). It runs the
capture once, cold: this is the chainer program plus tagged lines. mk_replay.py then builds the replay file, and the C key
check (t_cc) decides HIT or MISS. In the warm rounds the replay file answers each rewritten query with pln-qi. pln-qi runs
the in-process kernel (patch 0013, cettapack_pln_answers), checks for a proof fact, then joins and prints. A query with no
native answer falls back to the chainer after lazy ingest. Whole-file gate: in every round the replay stdout must be byte-equal to the
plain program's stdout, with the same exit status. A file that fails the gate, the key check, or the cost rule is kept on
the chainer.

"Served natively" in this report is counted by bench/sc-cov/p2c_served.py from the router's own runs, never from the
exporter. An id counts only if four conditions hold. (1) Its file passes every round's gate, the capture check and the key HIT, and has no
keep marker. (2) A diagnostic run of the served replay file, with CETTA_PLN_TRACE=1, prints the plain stdout byte for byte.
(3) The id's router query is a pln-qi, and the kernel lookup returned n > 0 for it. (4) No fallback marker names it.

## Order items

1. Proof form. proof_proto2.py renders J (marginal-proj) and same-source pools, FoldAll element proofs (P7), and one
   proof per root. tv_order.py knows J. A node that cannot be rendered (X overlap, unknown op or label) gets no proof
   fact, so its query falls back. It no longer prints a (?..) placeholder proof. Commits be77125, eda84c1 and 169df10.
2. Open queries (be77125). For a query whose statement has a variable, the capture loads the in-process kernel
   and prints (capq QX KERNEL-LIST CHAINER-ANSWERS) (bench/sc1/lazy/pln_capq.metta). mk_replay.py serves the query
   natively (pln-qi) only if the kernel's bound atoms equal the chainer's answer statements as a sequence: the same atoms,
   multiplicity and order, at most 64 answers. Otherwise the query stays on pln-qo, the chainer. The decision and its reason
   are logged in PREFIX.openq.log (openq_decide in mk_replay.py). Fixture: bench/sc1/lazy/openq_fixture.sh.
   Extension in this phase (af1042a): closed queries get the same treatment (CETTAPACK_P2C_CLOSEDQ, on by default with
   CETTAPACK_P2C). For each closed query the capture computes what pln-qi would print natively, using the same kernel
   list, guard, join and pattern unify, with the replay's proof facts loaded. It prints that next to the chainer's answers.
   mk_replay.py serves the query natively only if the two printed lists are identical. Otherwise the replay calls the
   chainer for that query (pln-qi-full-fallback). The reason is logged in PREFIX.closedq.log. Before this change, one wrong
   native answer (a kernel TV difference, or a proof-form difference) failed the whole file's gate. Now it costs one
   query. The file gate is unchanged.
3. In-process kernel and C export. The 0013 delta (upstream/cetta-s2/p2c_0013_delta.py, gated by CETTAPACK_P2C) adds the
   F, U and J ops to the in-process kernel. Kernel answer identity: on all 215 suite ids, the in-process kernel's answers
   equal pln_kernel3's (bench/sc-cov/p2c_kernel_ident.py with t_ans.c). The C exporter (bench/sc1/cpx/cpx_exp.c) is ported
   to the P9, P5, P7 and p2c exporter and checked byte for byte against export_kb3.py (bench/sc1/cpx/p2c_cmp.sh). The 0014
   patch is refreshed from it (mk_patch0014.py).
4. The gen_lazy quoting bug (be77125): a statement inside a quoted proof-fact string is now escaped. frontier_pooling's
   replay file is readable, and its P5 ids are served. Related fixes: 611cdc7 handles compound-KB queries (pln-qraw; their
   proof facts are dropped). a3debe1 fixes a KB name followed by a newline, which had lost its @qN snapshot key.
5. Stratified ground_fold (3ca6208). The non-fold closure is grounded once. Each round's new fold results are tried as a
   semi-naive delta (fold_feeds). Results that do not feed are spliced in legacy order (fold_splice). A fold rule is
   re-evaluated only if it can read the new results (fold_reads). Exports are byte-identical to the legacy fixpoint
   (K3_FOLD_STRAT=0) on 96 of 97 programs. The remaining program, test_backward_open_query_results, times out in both
   modes: its grounding grows exponentially, so it is not comparable.

## Flags

CETTAPACK_P2C=0 (gen_lazy, mk_replay, the 0013 delta) and K3_P2C=0 (export_kb3.py) restore main 1217669's behaviour.
K3_FOLD_STRAT=0 restores the legacy ground_fold. CETTAPACK_P2C_CLOSEDQ=0 turns off only the closed-query check.
