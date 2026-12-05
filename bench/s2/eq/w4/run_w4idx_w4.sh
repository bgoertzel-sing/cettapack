#!/bin/sh
cd /hive/protomega/work/pln-s2
O=tmp/k3r/W4IDX; n=s1_w4
s=$(date +%s%N); timeout 900 python3 tmp/k3/export_kb3s2_w4idx.py tmp/k3/$n.metta $O/$n.map > $O/$n.dag 2> $O/$n.export.err; e=$?
ms=$(( ($(date +%s%N)-s)/1000000 ))
s=$(date +%s%N); timeout 120 tmp/bin/pln_kernel3 $O/$n.dag > $O/$n.out 2> $O/$n.kerr; k=$?
km=$(( ($(date +%s%N)-s)/1000000 ))
echo "$n export_rc=$e export_ms=$ms kernel_rc=$k kernel_ms=$km" >> $O/w4.log
echo done > $O/w4.done
