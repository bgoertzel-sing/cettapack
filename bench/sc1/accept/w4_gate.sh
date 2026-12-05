#!/bin/sh
# review 1 / cos 00:36: one w4 capture over the 20-min cap (TMO, default 2400 s), then the whole-file gate for w4.
# A plain w4 round takes ~22 min, so the chainer reference is the S1 chainer stdout sha256 (3/3 chainer rounds
# identical, same w4 file 45a0711a, same PeTTaChainer) instead of fresh plain rounds. Gate per round: replayed routed
# file stdout sha == REF and rc 0, the full-key C check HITs with a valid replay sha, and the expanded capture == REF.
# usage: w4_gate.sh OUTDIR      env: RUNS (3), IMG, TMO (2400), TCC
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OUT=${1:?outdir}; mkdir -p $OUT/o; RUNS=${RUNS:-3}; TMO=${TMO:-2400}; n=s1_w4
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; KERN=$IMG/cetta; TV=$IMG/tv_formulas.metta
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
EXP=$ROOT/bench/s1/kernel/export_kb3.py; CACHE=$OUT/cache; CCACHE=$OUT/ccache
TCC=${TCC:-/hive/protomega2/work/tmp/scp1/r1/b/t_cc}
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
REF=$(cut -c1-64 $ROOT/evidence/s1-2026-12-01/w4_chainer_stdout.sha256)
now() { date +%s%N; }; ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?; echo "$rc $(ms $s)"; }
echo "# w4_gate $(date -u +%FT%TZ) load=$(cut -d' ' -f1-3 /proc/loadavg) TMO=$TMO ref=$REF w4=$(sha256sum $X/$n.metta | cut -c1-8)" | tee -a $OUT/log.txt
s=$(now); r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt); t_py=$(ms $s); set -- $r; DAG=$3; MAP=$4
s=$(now); r=$($TCC cc $X/$n.metta $CCACHE $KEYOPT); t_c=$(ms $s); echo "CSIG cold $r wall_ms=$t_c" | tee -a $OUT/log.txt
s=$(now); python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err; t_pr=$(ms $s)
s=$(now); python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1; t_gen=$(ms $s)
set -- $(crun $n.capture $X/acc_$n.capture.metta); cap_rc=$1; t_cap=$2
echo "CAPTURE rc=$cap_rc ms=$t_cap lines=$(wc -l < $OUT/o/$n.capture.out)" | tee -a $OUT/log.txt
[ "$cap_rc" = 0 ] || { echo "W4_GATE capture failed rc=$cap_rc: w4 stays on the chainer" | tee -a $OUT/log.txt; exit 1; }
s=$(now); python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.capture.out $OUT/o/$n.capexp.out > /dev/null; t_mk=$(ms $s)
ce=$(sha256sum < $OUT/o/$n.capexp.out | cut -c1-64); [ "$ce" = "$REF" ] && ce=EQ || ce=DIFF
$TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta | tee -a $OUT/log.txt
echo "COLD $n sig_py_ms=$t_py csig_ms=$t_c proofs_ms=$t_pr gen_ms=$t_gen capture_ms=$t_cap mkreplay_ms=$t_mk capture_expanded_vs_ref=$ce" | tee -a $OUT/log.txt
for r in $(seq 1 $RUNS); do
  f=$X/acc_$n.replay.metta; s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $f); vs=$(ms $s); sst=${cr%% *}
  [ "$sst" = HIT ] || { echo "$n replay r$r sigst=$sst -> chainer" | tee -a $OUT/log.txt; continue; }
  set -- $(crun $n.replay.r$r $f); h=$(sha256sum < $OUT/o/$n.replay.r$r.out | cut -c1-64)
  c=$(python3 $H/w4cmp2.py $OUT/o/$n.replay.r$r.out $ROOT/evidence/s1-2026-12-01/kernel/w4.kernel.out 2>&1 | tail -1)
  g=FAIL; [ "$1" = 0 ] && [ "$h" = "$REF" ] && [ $ce = EQ ] && g=PASS
  echo "$n replay r$r rc=$1 ms=$2 sig_ms=$vs lines=$(wc -l < $OUT/o/$n.replay.r$r.out) sigst=$sst stdout_vs_ref=$( [ "$h" = "$REF" ] && echo EQ || echo DIFF) $c GATE=$g" | tee -a $OUT/log.txt
done
echo W4_GATE_DONE | tee -a $OUT/log.txt
