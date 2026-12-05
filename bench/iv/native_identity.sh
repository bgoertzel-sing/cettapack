#!/bin/sh
# The in-process evaluator (bench/s2/cetta/pln_native.c, which includes pln_kernel3.c) built from main and from this
# branch, run through pln_native_test on the flag-off DAGs of flagoff_identity.sh (and the branch build on the flag-on
# DAGs of flagon_points.sh): outputs must be byte-identical. usage: native_identity.sh IDENT_OUTDIR FILELIST BASE_REV
set -u
OUT=${1:?out}; LIST=${2:?list}; BASE=${3:-c830219}; R=$(cd $(dirname $0)/../.. && pwd)
export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH; M=$OUT/main_src; rm -rf $M; mkdir -p $M
git -C $R archive $BASE bench/s1/kernel bench/s2/cetta | tar x -C $M
gcc -O2 -o $OUT/nt_main $M/bench/s2/cetta/pln_native_test.c $M/bench/s2/cetta/pln_native.c -lm || exit 1
gcc -O2 -o $OUT/nt_branch $R/bench/s2/cetta/pln_native_test.c $R/bench/s2/cetta/pln_native.c -lm || exit 1
for f in $(cat $LIST); do n=$(basename $f .metta)
  $OUT/nt_main $OUT/o/$n.main.dag > $OUT/o/$n.ntmain.out 2>&1; a=$?; $OUT/nt_branch $OUT/o/$n.br.dag > $OUT/o/$n.ntbr.out 2>&1; b=$?
  v=SAME; cmp -s $OUT/o/$n.ntmain.out $OUT/o/$n.ntbr.out || v=DIFF; on=-
  if [ -f $OUT/on/$n.dag ]; then $OUT/nt_branch $OUT/on/$n.dag > $OUT/on/$n.nt.out 2>&1; on=SAME; cmp -s $OUT/on/$n.nt.out $OUT/o/$n.ntbr.out || on=DIFF; fi
  echo "$n native_main_vs_branch=$v rc=$a/$b lines=$(wc -l < $OUT/o/$n.ntbr.out) flag_on_native_vs_off=$on"
done
echo NATIVE_DONE
