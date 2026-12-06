#!/bin/sh
# S4 route through the suite's own harness: unknown-dependence and
# unidentified-stated, sizes s/m/l, seeds 1-2, the adapter answering Bounded.
#   CGB_SRC=<ChainerGame-benchmarks 75f1ca9>/src ./run_s4route.sh OUTDIR
# Waits while load1 >= 8.
set -u
J=$(cd "$(dirname "$0")" && pwd)
O=$(mkdir -p "$1" && cd "$1" && pwd)
: > "$O/progress.log"
for F in unknown-dependence unidentified-stated; do for S in s m l; do for N in 1 2; do
  while [ "$(cut -d. -f1 /proc/loadavg)" -ge 8 ]; do sleep 20; done
  B="$O/${F}_${S}_s${N}"
  (cd "$CGB_SRC" && JSG_LIB="$J/build/libjsg.so" nice -n 10 python3 -m probes.cli run --family "$F" --size "$S" --seed "$N" \
     --rounds 20 --steps-per-query 16 --backend-class jsg_backend:JointKernel --backend-path "$J" > "$B.out" 2> "$B.err")
  echo "$F $S $N rc=$?" >> "$O/progress.log"
done; done; done
echo DONE >> "$O/progress.log"
