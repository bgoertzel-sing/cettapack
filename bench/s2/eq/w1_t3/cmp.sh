#!/bin/sh
cd /hive/protomega/work/pln-s2
: > tmp/t3/cmp.log
for n in $(cat tmp/k3/w1.names); do timeout 60 python3 tmp/t3/cmp_t3.py $n >> tmp/t3/cmp.log 2>&1; echo "$n cmp_rc=$?" >> tmp/t3/cmp.log; done
echo done > tmp/t3/cmp.done
