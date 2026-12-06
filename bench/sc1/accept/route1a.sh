#!/bin/sh
# 1a router for ONE program, with the opt-in sc-fe fast-edit path (cettapack sc-fe, review 1 finding 6).
# usage: route1a.sh OUT NAME          program = $X/NAME.metta; same env and defaults as accept.sh (IMG, TCC, TMO);
#                                     OUT/log.txt is the 1a cost ledger (accept.sh writes the same file).
# Order of decisions, each logged as one 'ROUTE NAME <path> key=value ...' ledger line:
#   1. t_cc cc key HIT (cache entry from accept.sh or an earlier full route) -> answer from the cached replay   (path=hit)
#   2. MISS and CETTAPACK_FAST_EDIT=1: bench/sc-fe/fe_route.py with FE_REC (fe_check record of the unedited base)
#      and FE_MEMO; 'FE fast F' -> answer from F now (path=fe_fast). Its background gate (fe_verify.py, nice 19,
#      one at a time) appends 'FE-GATE NAME agree|MISMATCH ... fe_mismatch_total=N' to this ledger, and on
#      MISMATCH revokes the program sha, its memo entries and the served replay file. 'FE full ...' -> step 3.
#   3. full 1a rebuild: export (sigcache), proofs, gen, capture, mk_replay, t_cc put, then the replay (path=full).
# With CETTAPACK_FAST_EDIT unset, step 2 is skipped and nothing under bench/sc-fe is run.
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OUT=${1:?outdir}; n=${2:?name}; mkdir -p $OUT/o; TMO=${TMO:-1200}
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples
EXP=$ROOT/bench/s1/kernel/export_kb3.py; KERN=$IMG/cetta; CACHE=$OUT/cache; CCACHE=$OUT/ccache; TV=$IMG/tv_formulas.metta
TCC=${TCC:-/hive/protomega2/work/tmp/scp1/r1/b/t_cc}; KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
[ -f $OUT/deny.txt ] || cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
now() { date +%s%N; }
ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?; echo "$rc $(ms $s)"; }
P=$X/$n.metta; R=$X/acc_$n.replay.metta; t0=$(now)
for c in $(grep -v '^#' $ROOT/bench/s2/inproc/chainer_only.txt); do [ $c = $n ] && { set -- $(crun $n.route $P); echo "ROUTE $n chainer_only rc=$1 answer_ms=$2" >> $OUT/log.txt; exit 0; }; done
r=$($TCC cc $P $CCACHE $KEYOPT --replay $R 2>/dev/null); st=${r%% *}
if [ "$st" = HIT ]; then
  set -- $(crun $n.route $R); echo "ROUTE $n hit rc=$1 answer_ms=$2 total_ms=$(ms $t0)" >> $OUT/log.txt; exit 0
fi
if [ "${CETTAPACK_FAST_EDIT:-}" = 1 ]; then
  fr=$(python3 $ROOT/bench/sc-fe/fe_route.py $P $X/fe_$n --rec ${FE_REC:?FE_REC} --memo ${FE_MEMO:?FE_MEMO} --ledger $OUT/log.txt 2>/dev/null)
  case "$fr" in
    "FE fast "*) set -- $fr; F=$3; ck=$4; rb=$5; set -- $(crun $n.route $F)
      echo "ROUTE $n fe_fast rc=$1 check_ms=$ck rebuild_ms=$rb answer_ms=$2 total_ms=$(ms $t0)" >> $OUT/log.txt; exit 0 ;;
    *) fe="${fr#FE }"; fe=$(echo "$fe" | tr ' ' '_') ;;
  esac
else fe=off; fi
r=$(python3 $SC1/sigcache.py $P --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt); set -- $r; DAG=$3; MAP=$4
python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err
python3 $SC1/lazy/gen_lazy.py $P $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1
set -- $(crun $n.capture $X/acc_$n.capture.metta); cap_rc=$1
rm -f $R; python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.capture.out $OUT/o/$n.capexp.out > /dev/null 2> $OUT/o/$n.mk.err
if [ "$cap_rc" = 0 ] && [ -f $R ]; then
  $TCC put $P $CCACHE $KEYOPT --replay $R > /dev/null
  set -- $(crun $n.route $R); echo "ROUTE $n full rc=$1 capture_rc=$cap_rc fe=$fe answer_ms=$2 total_ms=$(ms $t0)" >> $OUT/log.txt
else  # capture aborted (e.g. a test form now fails): no replay, no cache entry; the answer is the chainer's own run
  set -- $(crun $n.route $P); echo "ROUTE $n full_chainer rc=$1 capture_rc=$cap_rc fe=$fe answer_ms=$2 total_ms=$(ms $t0)" >> $OUT/log.txt
fi
