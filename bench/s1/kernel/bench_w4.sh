#!/bin/sh
. /hive/protomega/work/cetta-toolchain/env.sh >/dev/null 2>&1
cd /hive/protomega/work/pln-s1/kernel
for r in 1 2 3; do BENCH_REPS=1000 ../shim/gnutime -f 'proc %e %U %S %M' ./pln_bench w4.kb > w4bench.r$r.out 2> w4bench.r$r.err; grep -a 'BENCH\|proc' w4bench.r$r.err | tr '\n' ' '; echo; done
sha256sum w4bench.r1.out w4bench.r2.out w4bench.r3.out w4.kernel.out | cut -c1-16
echo BENCH4_DONE
