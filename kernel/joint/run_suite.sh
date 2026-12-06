#!/bin/sh
# Acceptance 1 and 4: every family/size of design section 3.2 (plus the sizes
# between), seeds 1 and 2, through the suite's CLI with the adapter.
#   CGB_SRC=<ChainerGame-benchmarks 75f1ca9>/src ./run_suite.sh OUTDIR
# Waits while load1 >= 8 (vm2 is shared).  Tabulate: python3 suite_table.py OUTDIR
set -u
J=$(cd "$(dirname "$0")" && pwd)
O=$(mkdir -p "$1" && cd "$1" && pwd)
: > "$O/progress.log"
jobs() {
  for N in 1 2; do
    for s in pair s m l; do echo "explaining-away $s $N flat"; echo "explaining-away $s $N nested"; done
    for s in w2 w3 w4 w5 w6 w7 w8 w10; do echo "treewidth $s $N flat"; done
    for f in interventions shared-evidence late-evidence lures; do for s in s m l; do echo "$f $s $N flat"; done; done
  done
}
jobs | while read F S N C; do
  while [ "$(cut -d. -f1 /proc/loadavg)" -ge 8 ]; do sleep 20; done
  T=""; [ "$C" = nested ] && T=_nested
  B="$O/${F}_${S}_s${N}$T"
  (cd "$CGB_SRC" && JSG_LIB="$J/build/libjsg.so" nice -n 10 python3 -m probes.cli run --family "$F" --size "$S" --seed "$N" \
     --rounds 20 --steps-per-query 16 --compounds "$C" --backend-class jsg_backend:JointKernel --backend-path "$J" > "$B.out" 2> "$B.err")
  echo "$F $S $N $C rc=$?" >> "$O/progress.log"
done
echo DONE >> "$O/progress.log"
