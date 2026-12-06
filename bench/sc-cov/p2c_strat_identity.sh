#!/bin/sh
# p2c_strat_identity.sh OUTDIR FILE... : export every FILE (absolute paths) with K3_FOLD_STRAT=0 (legacy fixpoint rounds)
# and K3_FOLD_STRAT=1 (p2c stratified ground_fold); compare dag, map and stderr byte for byte. PYTHONHASHSEED=0.
O=$1; shift; H=$(cd "$(dirname "$0")" && pwd); X=$H/../s1/kernel/export_kb3.py; mkdir -p $O; s=0; d=0
for f in "$@"; do
  b=$(basename $f .metta); [ -e $O/$b.0.dag ] && b=${b}_$(echo $f | md5sum | cut -c1-6)
  rc0=0; rc1=0
  for m in 0 1; do PYTHONHASHSEED=0 K3_FOLD_STRAT=$m timeout ${STRAT_TMO:-300} python3 $X $f $O/$b.$m.map > $O/$b.$m.dag 2> $O/$b.$m.err; eval rc$m=$?; done
  # p2c: an export that times out (rc 124) writes no map; two timeouts are not comparable, not a DIFF
  if [ $rc0 = 124 ] && [ $rc1 = 124 ]; then t=$((t+1)); echo "$b BOTH_TIMEOUT"; continue; fi
  r=""; [ $rc0 = $rc1 ] || r=" rc($rc0/$rc1)"; for e in dag map err; do cmp -s $O/$b.0.$e $O/$b.1.$e || r="$r $e"; done
  if [ -z "$r" ]; then s=$((s+1)); echo "$b SAME"; else d=$((d+1)); echo "$b DIFF$r"; fi
done
echo "STRAT_IDENTITY same=$s diff=$d both_timeout=${t:-0}"
