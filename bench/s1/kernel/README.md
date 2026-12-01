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

## Quick use
    python3 export_kb2.py PROGRAM.metta out.names > out.kb
    gcc -O2 -ffp-contract=off -std=c11 -o pln_kernel2 pln_kernel2.c
    ./pln_kernel2 out.kb            # prints "Q id (STV s c)" or "Q id ()"

## w4 and the pop-os follow-on
- ../gen_w4.py: w4 static-KB workload (seed 20261201 committed; paths 10, depth 4, repeat 2).
- ../run_s1_popos.sh OUTDIR: RUNS=5 (default) chainer vs kernel on w3 and w4, cold processes,
  ingestion / kernel build / query phase timed separately; writes OUTDIR/SUMMARY.txt and SHA256SUMS.
  Prerequisite: bench/s0/build_s0_cetta.sh base (build/s0/cetta-base) as in S0.

## Scope limits (S1)
Kernel covers static KBs with Implication/And/CTV rules (w3, w4). Not yet in C: inheritance lift +
pos/neg scaffolds, Inversion reverse edges, base-rate folds (w2), proof-term output. See doc section 3.
