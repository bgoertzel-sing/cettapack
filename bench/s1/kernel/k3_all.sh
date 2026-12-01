#!/bin/sh
# k3_all.sh: export each w1 example to an op DAG, evaluate with pln_kernel3, compare with the example's expected STVs
E=${EXAMPLES:-/hive/protomega/work/pln-s1/survey/PeTTaChainer-traced/pettachainer/metta/examples}  # PeTTaChainer b0e24f9b metta/examples
O=${OUTDIR:-/hive/protomega/work/pln-s1/out/k3}; mkdir -p $O
R=${REFDIR:-/hive/protomega/work/pln-s1/out/s1tr5/w1-examples}  # traced chainer r1 stdout per example
for f in $R/*.r1.stdout; do n=$(basename $f .r1.stdout)
  if ! timeout 20 python3 export_kb3.py $E/$n.metta $O/$n.map > $O/$n.dag 2> $O/$n.err; then echo "$n EXPORT_FAIL $(tail -n1 $O/$n.err | cut -c1-120)"; continue; fi
  ./pln_kernel3 $O/$n.dag > $O/$n.k3 2>> $O/$n.err || { echo "$n KERNEL_FAIL rc=$?"; continue; }
  echo "$n nodes=$(head -n1 $O/$n.dag | cut -d' ' -f2) queries=$(grep -c '^Q' $O/$n.map) answers=$(grep -c '^Q' $O/$n.k3) none=$(grep -c none $O/$n.k3)"
done
