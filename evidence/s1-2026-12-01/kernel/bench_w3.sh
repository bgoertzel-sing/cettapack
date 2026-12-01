#!/bin/sh
. /hive/protomega/work/cetta-toolchain/env.sh >/dev/null 2>&1
cd /hive/protomega/work/pln-s1/kernel
gcc -O2 -ffp-contract=off -std=c11 -Wall -o pln_bench pln_bench.c 2>&1 | grep -v misleading | head -n 5; echo GCC_EXIT=$?
for r in 1 2 3; do BENCH_REPS=10000 ./pln_bench w3full.kb > w3bench.r$r.out 2> w3bench.r$r.err; grep BENCH w3bench.r$r.err; tail -n 1 w3bench.r$r.err; done
sha256sum w3bench.r1.out w3bench.r2.out w3bench.r3.out w3full.r1.out | cut -c1-16
echo BENCH_DONE
