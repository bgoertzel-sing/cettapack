#!/bin/sh
# C signature + in-process-style C export (bench/sc1/cpx, t_cc = cpx_compile): cold MISS (signature + C export of
# dag/map into the cache) and 3 warm HITs per workload, wall ms per process. The C signature equals sigcache.py's
# kb/dyn hashes (bench/sc1/cpx/run_cc.sh); the C export is byte-identical to export_kb3.py (Do 2b).
# usage: csig.sh T_CC OUTDIR NAME...
T=$1; O=$2; shift 2; X=${X:-/hive/protomega2/work/tmp/scp1/img2/examples}; mkdir -p $O; rm -rf $O/cache
for n in "$@"; do
  s=$(date +%s%N); r=$($T cc $X/$n.metta $O/cache); w=$(( ($(date +%s%N)-s)/1000000 ))
  set -- $r; echo "CSIG $n cold=$1 wall_ms=$w $3 $4"
  for i in 1 2 3; do s=$(date +%s%N); r=$($T cc $X/$n.metta $O/cache); w=$(( ($(date +%s%N)-s)/1000000 )); set -- $r; echo "CSIG $n warm$i=$1 wall_ms=$w $3"; done
done
