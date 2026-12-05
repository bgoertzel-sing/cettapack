#!/bin/sh
cd /hive/protomega/work/pln-s2
O=tmp/k3r/W4IDX; : > $O/reg.log
for n in $(cat tmp/k3/w1.names) s0_w2_wmtm s0_w3_benchgen; do
s=$(date +%s%N); timeout 300 python3 tmp/k3/export_kb3s2_w4idx.py tmp/img-s2/examples/$n.metta $O/$n.map > $O/$n.dag 2> $O/$n.export.err; e=$?
ms=$(( ($(date +%s%N)-s)/1000000 ))
cmp -s $O/$n.dag tmp/k3r/R1Q/$n.dag && d=SAME || d=DIFF; cmp -s $O/$n.map tmp/k3r/R1Q/$n.map && m=SAME || m=DIFF
echo "$n export_rc=$e ms=$ms dag=$d map=$m" >> $O/reg.log
done
echo done > $O/reg.done
