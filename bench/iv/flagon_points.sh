#!/bin/sh
# Flag on, same workloads: prepend (cettapack-contract interval-andor), export + evaluate, drop the interval fields
# (lo hi) from Q lines and compare with the flag-off kernel output: the point and confidence must be unchanged.
# usage: flagon_points.sh IDENT_OUTDIR FILELIST   (IDENT_OUTDIR from flagoff_identity.sh: k3_branch, o/<n>.kbr.out)
set -u
OUT=${1:?out}; LIST=${2:?list}; R=$(cd $(dirname $0)/../.. && pwd); export PYTHONHASHSEED=0; mkdir -p $OUT/on
for f in $(cat $LIST); do n=$(basename $f .metta)
  while [ $(cut -d. -f1 /proc/loadavg) -ge 8 ]; do sleep 20; done
  { echo '(cettapack-contract interval-andor)'; cat $f; } > $OUT/on/$n.metta
  python3 $R/bench/s1/kernel/export_kb3.py $OUT/on/$n.metta $OUT/on/$n.map > $OUT/on/$n.dag 2>/dev/null; a=$?
  $OUT/k3_branch $OUT/on/$n.dag > $OUT/on/$n.kout 2>&1; b=$?
  iv=$(tail -n +2 $OUT/on/$n.dag | grep -c '^[IJN] '); ql=$(grep -c '^Q .* .* .* .* .* .*$' $OUT/on/$n.kout)
  awk '$1=="Q" && NF==7 {NF=5} $1=="Q" {print}' $OUT/on/$n.kout > $OUT/on/$n.qpts; grep '^Q' $OUT/o/$n.kbr.out > $OUT/on/$n.qoff
  v=SAME; cmp -s $OUT/on/$n.qpts $OUT/on/$n.qoff || v=DIFF  # Q lines only: the fire-count line moves A/B/M -> I/J/N
  echo "$n points_vs_flag_off=$v q_lines=$(wc -l < $OUT/on/$n.qoff) rc=$a/$b interval_ops=$iv interval_answers=$ql"
done
echo FLAGON_DONE
