#!/bin/sh
# p2b_identity.sh OLD_EXPORTER NEW_EXPORTER EXDIR W4 OUT : acceptance 5. Export each 1a workload (EXDIR/<name>.metta)
# and w4 with the p2a exporter and with the p2b exporter, twice: new ops off (K3_P5=0 K3_P7=0) and on (default).
# Compares dag, map and stderr byte for byte. PYTHONHASHSEED=0 as everywhere in sc-cov.
OLD=$1; NEW=$2; EX=$3; W4=$4; O=$5; mkdir -p "$O"
NAMES="base_rate_acceptance_game_pettachainer deductionrevision direct existential_residual flyingraven machine_failure_inversion raveninduction raveninduction_implication_pettachainer s0_w2_wmtm s0_w3_benchgen smokes stationops_fold_inverse toothbrush"
for n in $NAMES w4; do
  f=$EX/$n.metta; [ $n = w4 ] && f=$W4
  PYTHONHASHSEED=0 python3 $OLD $f $O/$n.old.map > $O/$n.old.dag 2> $O/$n.old.err; r0=$?
  PYTHONHASHSEED=0 K3_P5=0 K3_P7=0 python3 $NEW $f $O/$n.off.map > $O/$n.off.dag 2> $O/$n.off.err; r1=$?
  PYTHONHASHSEED=0 python3 $NEW $f $O/$n.on.map > $O/$n.on.dag 2> $O/$n.on.err; r2=$?
  for m in off on; do
    s=SAME; for x in dag map err; do cmp -s $O/$n.old.$x $O/$n.$m.$x || s="DIFF($x)"; done
    echo "$n flag-$m $s rc=$r0/$([ $m = off ] && echo $r1 || echo $r2) dag_lines=$(wc -l < $O/$n.$m.dag) sha=$(sha256sum $f | cut -c1-16)"
  done
done
