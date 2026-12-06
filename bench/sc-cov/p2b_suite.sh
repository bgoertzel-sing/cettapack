#!/bin/sh
# p2b_suite.sh EXPORTER KERNEL KDIR REFDIR IMG OUT.tsv : the sc-cov suite (p2a files_q.txt + p2b py_conjunction_frontier)
# through EXPORTER + KERNEL, compared with the chainer references (cov_cmp2.py: TV-exact and bound-atom columns).
X=$1; K=$2; O=$3; R=$4; IMG=$5; T=$6; H=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$H/../.." && pwd)
F="$(cat $ROOT/evidence/p2a-2026-12-05/coverage/files_q.txt) pytests/py_conjunction_frontier.metta"
rm -rf "$O"; (cd "$IMG" && XTMO=${XTMO:-60} KERNEL=$K sh $H/run_kern.sh "$X" "$O" "$IMG" $F)
STEMS=$(for f in $F; do b=$(basename $f .metta); echo ${b#test_}; done)
python3 $H/cov_cmp2.py "$R" "$O" "$T" $STEMS
