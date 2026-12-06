#!/bin/sh
# Flag off = byte-identical to main: for each file (13 1a workloads + w4), export with main's export_kb3.py and this
# branch's, PYTHONHASHSEED=0; sha256 of DAG and map; then evaluate the DAG with main's and this branch's pln_kernel3
# (stdout + stderr fire counts). usage: flagoff_identity.sh OUTDIR FILELIST BASE_REV
set -u
OUT=${1:?out}; LIST=${2:?list}; BASE=${3:-c830219}; mkdir -p $OUT/o
R=$(cd $(dirname $0)/../.. && pwd); K=$R/bench/s1/kernel
export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH PYTHONHASHSEED=0
git -C $R show $BASE:bench/s1/kernel/export_kb3.py > $OUT/export_kb3_main.py
# the base kernel is built from its own tree (its pln_kernel3.c includes its own tvi3.h, if any)
rm -rf $OUT/main_k && mkdir -p $OUT/main_k && git -C $R archive $BASE bench/s1/kernel | tar x -C $OUT/main_k
gcc -O2 -o $OUT/k3_main $OUT/main_k/bench/s1/kernel/pln_kernel3.c -lm || exit 1
gcc -O2 -o $OUT/k3_branch $K/pln_kernel3.c -lm
echo "# base $BASE exporter $(sha256sum $OUT/export_kb3_main.py | cut -c1-16) branch $(git -C $R rev-parse --short HEAD) exporter $(sha256sum $K/export_kb3.py | cut -c1-16)"
for f in $(cat $LIST); do n=$(basename $f .metta)
  while [ $(cut -d. -f1 /proc/loadavg) -ge 8 ]; do sleep 20; done
  python3 $OUT/export_kb3_main.py $f $OUT/o/$n.main.map > $OUT/o/$n.main.dag 2> $OUT/o/$n.main.err; a=$?
  python3 $K/export_kb3.py $f $OUT/o/$n.br.map > $OUT/o/$n.br.dag 2> $OUT/o/$n.br.err; b=$?
  d1=$(sha256sum < $OUT/o/$n.main.dag | cut -c1-16); d2=$(sha256sum < $OUT/o/$n.br.dag | cut -c1-16)
  m1=$(sha256sum < $OUT/o/$n.main.map | cut -c1-16); m2=$(sha256sum < $OUT/o/$n.br.map | cut -c1-16)
  $OUT/k3_main $OUT/o/$n.main.dag > $OUT/o/$n.kmain.out 2>&1; c=$?; $OUT/k3_branch $OUT/o/$n.br.dag > $OUT/o/$n.kbr.out 2>&1; e=$?
  k1=$(sha256sum < $OUT/o/$n.kmain.out | cut -c1-16); k2=$(sha256sum < $OUT/o/$n.kbr.out | cut -c1-16)
  ivops=$(tail -n +2 $OUT/o/$n.br.dag | grep -c '^[IJNK] ')
  v=SAME; [ $d1 = $d2 ] && [ $m1 = $m2 ] && [ $k1 = $k2 ] && [ $a$b$c$e = 0000 ] || v=DIFF
  echo "$n $v export_rc=$a/$b dag=$d1/$d2 map=$m1/$m2 kernel_rc=$c/$e kernel_out=$k1/$k2 interval_ops=$ivops"
done
echo IDENTITY_DONE
