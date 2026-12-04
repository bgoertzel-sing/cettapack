#!/bin/sh
# extra corpus: 55 edited KBs from the invalidation test + PeTTaChainer examples not in the 13
cd /hive/protomega2/work/tmp/scp1/cx; mkdir -p o2; PY=/hive/protomega2/work/cettapack/bench/s1/kernel/export_kb3.py; eq=0; ne=0
for f in ../inv/*.metta ../img/examples/*.metta; do n=$(basename $f .metta); [ -f o2/$n.py.dag ] && n=x_$n
 PYTHONHASHSEED=0 timeout 120 python3 $PY $f o2/$n.py.map > o2/$n.py.dag 2> o2/$n.py.err; prc=$?
 timeout 60 ./t_exp $f o2/$n.c.map > o2/$n.c.dag 2> o2/$n.c.err; rc=$?
 if [ $prc -ne 0 ]; then echo "$n PY_FAIL rc=$prc c_rc=$rc"; continue; fi
 if cmp -s o2/$n.py.dag o2/$n.c.dag && cmp -s o2/$n.py.map o2/$n.c.map && cmp -s o2/$n.py.err o2/$n.c.err; then eq=$((eq+1)); else ne=$((ne+1)); echo "$n DIFF rc=$rc"; fi
done
echo "EQ=$eq DIFF=$ne"; echo CMP2_DONE
