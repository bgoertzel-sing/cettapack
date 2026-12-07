#!/bin/sh
# jsg-integrate Do 1: suite-level ms per query, text path (JSG_ITEMS=0) vs structured evidence (JSG_ITEMS=1),
# through the suite's CLI and game loop.  Arms alternate per run, order flips per round.
#   CGB_SRC=<suite>/src ./items_bench.sh OUTDIR [ROUNDS]     Waits while load1 >= 8.
set -u
J=$(cd "$(dirname "$0")" && pwd); O=$(mkdir -p "$1" && cd "$1" && pwd); R=${2:-2}
for r in $(seq 1 $R); do
  for FS in "lures l" "lures m" "explaining-away l" "treewidth w10" "shared-evidence l" "late-evidence l"; do
    set -- $FS; ARMS="0 1"; [ $((r % 2)) = 0 ] && ARMS="1 0"
    for a in $ARMS; do
      while [ "$(cut -d. -f1 /proc/loadavg)" -ge 8 ]; do sleep 20; done
      B="$O/${1}_${2}_items${a}_r$r"
      (cd "$CGB_SRC" && JSG_ITEMS=$a JSG_LIB="$J/build/libjsg.so" python3 -m probes.cli run --family "$1" --size "$2" --seed 1 \
         --rounds 20 --steps-per-query 16 --backend-class jsg_backend:JointKernel --backend-path "$J" > "$B.out" 2> "$B.err")
      echo "$1 $2 items=$a r=$r rc=$? load1=$(cut -d' ' -f1 /proc/loadavg)" >> "$O/progress.log"
    done
  done
done
echo DONE >> "$O/progress.log"
