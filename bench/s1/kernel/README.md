# S1 PLN demand/supply kernel prototype (t-2026-11-30-cettapack-pln-kernel-s1-vm2)

Full write-up: docs/PLN_KERNEL_S1.md. Pins as S0: CeTTa a9b3a811 + upstream/cetta/0001-0004,
PeTTaChainer b0e24f9b, PeTTa e038e4db lib overlay, SWI-Prolog 10.0.2.

## Files
- pln_ref.py         Python reference of tv_formulas.metta @ b0e24f9b (And, ModusPonens, ImplicationCTV,
                     HeuristicNegativeBranch, CTVInversion, MemberInheritanceEvidence, base-rate folds).
- pln_kernel2.c      standalone kernel: demand (backward DFS from queries) + supply (forward, cached
                     (s,c) per atom, left-fold And, MP). Unboxed doubles. Build: gcc -O2 -ffp-contract=off -std=c11
- pln_bench.c        pln_kernel2.c + BENCH_REPS=N in-process timing loop (stderr: BENCH ... ns_per_batch).
- export_kb2.py      compileadd file -> flat KB (F id s c | R concl n prem.. s+ c+ s- c- | Q id) + names file.
- pln_fire_check.c, fire_export.py, fire_check.py
                     per-firing check against MeTTa ground truth from trace v5 (cpu-fire/cpu-out lines).
- canary_w3_all.py   w3 known-answer canary (all 3 answers bit-exact).
- w2_kernel_v3.py, answer_static_check.py, derive_tree.py   w2 analysis (doc 2.4/2.5).
- pln_kernel3.c, tvf3.h  v3 kernel for w1 end to end: adds Inversion (CTV pos/neg), revision/merge,
                     Or fold + OrProjection, weighted base-rate folds with prior, member-inheritance lifts.
- export_kb3.py      w1 example (compileadd/test/query) -> demand DAG for pln_kernel3 (doc 2.6).
                     Generic join; does not scale to w4 (timeout 300 s), so w4 uses export_kb2 + pln_kernel2.
- canaries/          per-formula canaries for pln_kernel3 (development scaffolding; 3b/3e/3k embedded expected values are stale at 1e-9..1e-12, see docs 2.6; equivalence evidence is end to end).
- run_w1_k3.sh       w1 paired timing (chainer vs export_kb3 + pln_kernel3), arm order alternating,
                     build/export/eval timed separately. sum_w1_k3.py OUTDIR RUNS -> per-example medians.
- check_w1_k3.py     w1 answer check: check_w1_k3.py KERNEL_DIR [CHAINER_DIR] compares each <ex>.k3 answer with the
                     expected STV (example tests, or chainer stdout for existential_residual), IEEE-exact; exit 1 on any
                     in-scope mismatch. Known non-exact/empty arms (flyingraven, brag, stationops) are reported, not counted.
- run_w4_k.sh        w4 paired timing (chainer vs export_kb2 + pln_kernel2), same design, plus a per-round
                     bit-exact answer check (answers.txt). ARMS=kernel|chainer|both.

## Quick use
    python3 export_kb2.py PROGRAM.metta out.names > out.kb
    gcc -O2 -ffp-contract=off -std=c11 -o pln_kernel2 pln_kernel2.c
    ./pln_kernel2 out.kb            # prints "Q id (STV s c)" or "Q id ()"

## w4 and the pop-os follow-on
- ../gen_w4.py: w4 static-KB workload (seed 20261201 committed; paths 10, depth 4, repeat 2).
- ../run_s1_popos.sh OUTDIR: RUNS=5 (default) chainer vs kernel, cold processes, on w3 and w4 (kernel2
  path; ingestion / build / query timed separately) and on w1 end to end (kernel/run_w1_k3.sh,
  OUTDIR/w1/SUMMARY.txt). Writes OUTDIR/SUMMARY.txt and SHA256SUMS.
  Prerequisite: bench/s0/build_s0_cetta.sh base (build/s0/image-base) as in S0.

## Scope limits (S1)
Exact (bit-identical to the chainer) on: Implication/And MP chains, CTV pos/neg, Inversion,
revision/merge, Or/OrProjection, member-inheritance lifts, base-rate folds fixed before first use
(w1 8 examples, w3, w4). Not reproduced: base-rate folds the chainer refines mid-search or across
queries (w1 flyingraven, brag; w2 Q1/Q4). Not in C: scaffolds, Compute-atom folds (stationops),
proof-term output, in-process integration. See doc sections 2.6, 3 and 6.
