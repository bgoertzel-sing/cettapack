#!/bin/sh
# p2a (i): t_exp built from the files in the refreshed 0014 patch vs export_kb3.py outputs (o/*.py.*)
cd /hive/protomega2/work/tmp/p2a/cx2; mkdir -p op; eq=0; ne=0
for d in o/*.py.dag; do n=$(basename $d .py.dag)
 f=/hive/protomega2/work/tmp/scp1/img2/examples/$n.metta; [ -f $f ] || f=/hive/protomega2/work/tmp/scp1/img/examples/$n.metta; [ -f $f ] || f=/hive/protomega2/work/tmp/scp1/s0/$n.metta; [ -f $f ] || f=/hive/protomega2/work/tmp/scp1/suite/$n.metta
 timeout 120 pt2/t_exp $f op/$n.map > op/$n.dag 2> op/$n.err
 if cmp -s o/$n.py.dag op/$n.dag && cmp -s o/$n.py.map op/$n.map && cmp -s o/$n.py.err op/$n.err; then eq=$((eq+1)); else ne=$((ne+1)); echo "$n DIFF"; fi
done; echo "PATCH0014 BYTE_EQ=$eq DIFF=$ne"
