#!/bin/sh
# w4 without a fresh chainer run (a w4 chainer run takes ~1300 s, over the 20-min CeTTa cap): run the routed file
# (gen_lazy: 20 directive queries in place via pln-qi, 39920 compileadds deferred, kernel loaded lazily) RUNS times
# and compare the whole stdout with the S1 chainer reference sha256 (evidence/s1-2026-12-01/w4_chainer_stdout.sha256,
# 3/3 chainer rounds identical, same w4 file sha 45a0711a, same PeTTaChainer).
# usage: w4_route.sh OUTDIR
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; O=$1; RUNS=${RUNS:-3}; mkdir -p $O
REF=$(cut -c1-64 $(dirname $0)/../../../evidence/s1-2026-12-01/w4_chainer_stdout.sha256)
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
echo "# w4_route $(date -u +%FT%TZ) load=$(cut -d' ' -f1-3 /proc/loadavg) ref=$REF w4=$(sha256sum $IMG/examples/s1_w4.metta | cut -c1-8)"
for r in $(seq 1 $RUNS); do
  s=$(date +%s%N); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native examples/acc_s1_w4.route.metta > $O/r$r.out 2> $O/r$r.err); rc=$?
  ms=$(( ($(date +%s%N)-s)/1000000 )); h=$(sha256sum < $O/r$r.out | cut -c1-64)
  c=$(python3 $(dirname $0)/w4cmp2.py $O/r$r.out $(dirname $0)/../../../evidence/s1-2026-12-01/kernel/w4.kernel.out)
  echo "w4 route r$r rc=$rc ms=$ms lines=$(wc -l < $O/r$r.out) $( [ "$h" = "$REF" ] && echo STDOUT_EQ_CHAINER || echo STDOUT_DIFF)" $c
done
echo W4_DONE
