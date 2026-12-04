#!/bin/sh
# acceptance 1 TV-EQ: for each NAME, the acc_NAME.route.metta of an accept.sh run -> tvcmp file, one run, check
# usage: run_tveq.sh OUTDIR NAME...
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; O=$1; shift; mkdir -p $O; H=$(cd $(dirname $0) && pwd)
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
for n in "$@"; do
  python3 $H/tveq.py mk $X/acc_$n.route.metta $X/acc_$n.tveq.metta > /dev/null
  (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native $X/acc_$n.tveq.metta > $O/$n.tveq.out 2> $O/$n.tveq.err); rc=$?
  echo "== $n rc=$rc"; python3 $H/tveq.py check $O/$n.tveq.out
done
echo TVEQ_DONE
