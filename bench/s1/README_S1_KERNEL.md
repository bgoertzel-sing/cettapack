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
Every workload is paired per round, and the arm order alternates by round (odd rounds chainer first,
even rounds kernel first). Every process is cold (a fresh process per run).
1. Generates w4 with bench/s1/gen_w4.py and checks it against the expected sha256 prefix 45a0711a.
   The seed 20261201 is fixed in the script; paths 10, depth 4, each query issued twice.
2. Prepares build/s0/image-base and the w3 workload with bench/s0/run_workloads.sh base, RUNS=0
   (no chainer runs there).
3. w1: kernel/run_w1_k3.sh (11 examples timed, 8 in scope), then kernel/check_w1_k3.py per round.
   The check compares the kernel with the chainer's actual printed values from the same round, i.e. the
   part before ", should" on each `is` line, and not with the examples' expected values (review 3 finding 2).
4. w3 and w4: kernel/run_pair_k2.sh (review 3 finding 1; the earlier version ran all chainer runs first
   and all kernel runs after them). The kernel arm rebuilds pln_kernel2 every round and times the build,
   the ingestion (export_kb2.py) and the query process (pln_kernel2) separately. All three are counted
   in the end-to-end kernel time. pln_bench (built once) then gives the in-process query time per batch
   (BENCH_REPS, default 1000), which is reported separately and not counted. answers.txt holds the
   per-round bit-exact compare (last STV of each chainer answer line vs the kernel's Q lines). A count
   mismatch, a non-exact answer or a non-zero exit fails that round.
5. kernel/sum_s1_popos.py writes SUMMARY.txt from the time files only: the median [min..max] over
   rounds of the chainer time and of the kernel build, export, query and total times, the paired speedup
   per round (chainer_r / kernel_r) and the per-round equivalence lines. SHA256SUMS covers all outputs
   except the .metta files. The script exits 1 if any equivalence check fails.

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
