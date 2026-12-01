# S1 PLN demand/supply kernel: pop-os RUNS=5 follow-on

The vm2 numbers in docs/PLN_KERNEL_S1.md are indicative only (shared host, RUNS=3).
This script repeats them on pop-os with RUNS=5, using cold, paired processes.

## Prerequisites
- A cettapack worktree on branch hive/t-2026-11-30-cettapack-pln-kernel-s1-vm2 (or after it is merged).
- The S0 base image already built: `bench/s0/build_s0_cetta.sh base`, which gives build/s0/image-base
  with CeTTa a9b3a811 + upstream/cetta/0001-0004, PeTTaChainer b0e24f9b, PeTTa e038e4db and SWI-Prolog 10.0.2.
- python3, gcc, and GNU time at /usr/bin/time (or set TIME_BIN=/path/to/gnu-time).

## Run
    RUNS=5 bench/s1/run_s1_popos.sh /path/to/outdir
Optional: BENCH_REPS (default 1000) sets how many timed demand+supply repetitions run inside the
kernel process. TIME_BIN overrides the time binary.

## What it does
1. Generates w4 with bench/s1/gen_w4.py. The seed 20261201 is fixed in the script; paths 10,
   depth 4, each query issued twice. Expected file sha256 prefix: 45a0711a.
2. Chainer: w3 through bench/s0/run_workloads.sh base (RUNS times), then w4 with the same cetta
   command line (timeout 3600). Each run is a fresh process.
3. Kernel: builds bench/s1/kernel/pln_bench.c once (timed). For each workload and run, it times
   ingestion (export_kb2.py: compileadd text -> flat KB) and the kernel run separately. The kernel
   prints `BENCH reps=N ns_per_batch=...` on stderr, which is the in-process query time.
4. Writes SUMMARY.txt with the answer counts, a bit-exact TV compare of kernel vs chainer (last STV
   of each answer line), and every time line. Writes SHA256SUMS over all outputs except the .metta file.

## Files
- gen_w4.py: w4 static-KB generator. It wraps bench/s0/gen_workloads.gen_benchgen unchanged.
- kernel/pln_kernel2.c: C demand/supply kernel with unboxed (s,c) TVs. Schemas: And (left fold),
  Modus Ponens over Implication rules, static facts.
- kernel/pln_bench.c: pln_kernel2.c plus the BENCH_REPS timing loop only. Output is identical.
- kernel/pln_ref.py: independent Python reference for the formulas, used for the equivalence checks.
- kernel/export_kb2.py: ingestion. Turns a compileadd .metta file into the flat KB (F/R/Q lines).
- kernel/fire_*.py, pln_fire_check.c: firing-count and bit-exact formula checks (doc section 1, 2.3).
- kernel/canary_w3_all.py, w2_kernel_v3.py, answer_static_check.py, derive_tree.py: equivalence
  checks for w1-w3 (doc section 2).

## Reading the results
The numbers are labelled indicative unless this script produced them on pop-os with RUNS=5.
Read the go/no-go in docs/PLN_KERNEL_S1.md section 6 together with SUMMARY.txt. A kernel TV that
differs from the chainer is a finding to explain (see doc sections 2.4 and 2.5), not noise.
