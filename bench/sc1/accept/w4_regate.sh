#!/bin/sh
# p2a (ii): the replay half of w4_gate.sh on the current gen_lazy/pln_lazy, reusing a finished w4_gate run's capture.
# Valid only when the capture program is byte-identical (checked here: capture.metta of the old and new generation).
# usage: w4_regate.sh OLDOUT NEWOUT      env: RUNS (3), IMG, TMO (2400), TCC
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OLD=${1:?old w4_gate outdir}; OUT=${2:?outdir}; mkdir -p $OUT/o; RUNS=${RUNS:-3}; TMO=${TMO:-2400}; n=s1_w4
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; KERN=$IMG/cetta; TV=$IMG/tv_formulas.metta
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
EXP=$ROOT/bench/s1/kernel/export_kb3.py; CCACHE=$OUT/ccache; TCC=${TCC:-/hive/protomega2/work/tmp/scp1/r1/b/t_cc}
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
REF=$(cut -c1-64 $ROOT/evidence/s1-2026-12-01/w4_chainer_stdout.sha256)
grep -q W4_GATE_DONE $OLD/log.txt || { echo "old run not done"; exit 1; }
DAG=$(ls $OLD/cache/*/kb.dag | head -1); MAP=${DAG%.dag}.map
now() { date +%s%N; }; ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?; echo "$rc $(ms $s)"; }
echo "# w4_regate $(date -u +%FT%TZ) load=$(cut -d' ' -f1-3 /proc/loadavg) old=$OLD gen_lazy=$(sha256sum $SC1/lazy/gen_lazy.py | cut -c1-8) pln_lazy=$(sha256sum $SC1/lazy/pln_lazy.metta | cut -c1-8)" | tee -a $OUT/log.txt
cp $X/acc_$n.capture.metta $OUT/o/old.capture.metta
python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OLD/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1
cmp -s $OUT/o/old.capture.metta $X/acc_$n.capture.metta && cs=SAME || cs=DIFF; echo "capture program old vs new: $cs" | tee -a $OUT/log.txt
[ $cs = SAME ] || { echo "W4_REGATE capture program changed: needs a full w4_gate.sh run" | tee -a $OUT/log.txt; exit 1; }
python3 $SC1/lazy/mk_replay.py $X/acc_$n $OLD/o/$n.capture.out $OUT/o/$n.capexp.out > /dev/null
ce=$(sha256sum < $OUT/o/$n.capexp.out | cut -c1-64); [ "$ce" = "$REF" ] && ce=EQ || ce=DIFF
$TCC cc $X/$n.metta $CCACHE $KEYOPT > /dev/null; $TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta | tee -a $OUT/log.txt
echo "capture_expanded_vs_ref=$ce" | tee -a $OUT/log.txt
for r in $(seq 1 $RUNS); do
  f=$X/acc_$n.replay.metta; s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $f); vs=$(ms $s); sst=${cr%% *}
  [ "$sst" = HIT ] || { echo "$n replay r$r sigst=$sst -> chainer" | tee -a $OUT/log.txt; continue; }
  set -- $(crun $n.replay.r$r $f); h=$(sha256sum < $OUT/o/$n.replay.r$r.out | cut -c1-64)
  c=$(python3 $H/w4cmp2.py $OUT/o/$n.replay.r$r.out $ROOT/evidence/s1-2026-12-01/kernel/w4.kernel.out 2>&1 | tail -1)
  g=FAIL; [ "$1" = 0 ] && [ "$h" = "$REF" ] && [ $ce = EQ ] && g=PASS
  echo "$n replay r$r rc=$1 ms=$2 sig_ms=$vs lines=$(wc -l < $OUT/o/$n.replay.r$r.out) sigst=$sst stdout_vs_ref=$( [ "$h" = "$REF" ] && echo EQ || echo DIFF) $c GATE=$g" | tee -a $OUT/log.txt
done
echo W4_REGATE_DONE | tee -a $OUT/log.txt
