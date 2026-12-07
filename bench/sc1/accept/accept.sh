#!/bin/sh
# sc-p1 acceptance run: cold ledger + whole-file gate + warm paired timings (S2 4.5 method: fresh process per
# run, arms interleaved per workload, arm order alternating per round, RUNS rounds, medians).
# usage: accept.sh OUTDIR NAME...      env: RUNS (3), IMG (tmp/scp1/img2), TMO (1200 s per run)
# Arms per round: plain (chainer-only program) | replay (routed file, + signature HIT check) | route (routed,
# no replay) | skel (replay minus query directives) | load (skel + kernel load). chainer_only workloads (w2):
# the routed file is the original program, so only plain and replay(=plain) run.
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OUT=${1:?outdir}; shift; mkdir -p $OUT/o; RUNS=${RUNS:-3}; TMO=${TMO:-1200}
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
EXP=$ROOT/bench/s1/kernel/export_kb3.py; KERN=$IMG/cetta; CACHE=$OUT/cache; CCACHE=$OUT/ccache; KEEP=$OUT/ccache/keep; TV=$IMG/tv_formulas.metta
# review 1: full replay key = static forms + queries + exporter + cetta binary (kernel) + PeTTaChainer image
# (.metta in IMG + lib/, includes tv_formulas.metta) + TV lib + deny list. The router check is the C t_cc (TCC),
# which also checks the sha256 of the captured replay file stored in its cache entry (t_cc put).
TCC=${TCC:-/hive/protomega2/work/tmp/scp1/r1/b/t_cc}; KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
now() { date +%s%N; }
ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { # crun TAG FILE -> rc ms into $OUT/o/TAG.{out,err}, line to ledger
  s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?
  echo "$rc $(ms $s)"; }
CO=$(grep -v '^#' $ROOT/bench/s2/inproc/chainer_only.txt)
# jsg-integrate (opt-in, JSG=1): joint tier first (kernel/joint/e2e). route_prog.py accepts only a recorded
# ChainerGame program; any other file DECLINEs here (counted, reason logged) and takes the 1a path below unchanged.
# Same cetta binary ($KERN); jrun adds the janus python env. JSG unset: none of this runs.
JSGE=${JSGE:-$ROOT/kernel/joint/e2e}; JPYLIB=${JPYLIB:-/hive/protomega2/work/tmp/integ/janus_t/pylib}; JPYHOME=${JPYHOME:-/hive/protomega2/work/toolchain/masterenv}
jrun() { s=$(now); (cd $IMG && env -u PYTHONPATH LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$JPYLIB PYTHONHOME=$JPYHOME timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?
  echo "$rc $(ms $s)"; }
echo "# accept.sh $(date -u +%FT%TZ) host=$(hostname) nproc=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg) RUNS=$RUNS cetta=$(sha256sum $KERN | cut -c1-16)" | tee -a $OUT/log.txt
for n in "$@"; do
  co=0; for c in $CO; do [ $c = $n ] && co=1; done
  if [ "${JSG:-0}" = 1 ]; then
    if python3 $JSGE/route_prog.py $X/$n.metta $X/acc_$n.jsg.metta ${JSG_CHAINER:+--chainer} > $OUT/o/$n.jsg.log 2>&1; then
      echo "ROUTE $n jsg" | tee -a $OUT/log.txt
      jfail=0; r=1; while [ $r -le $RUNS ]; do set -- $(jrun $n.jsg.r$r $X/acc_$n.jsg.metta)
        echo "$n jsg r$r rc=$1 ms=$2 lines=$(wc -l < $OUT/o/$n.jsg.r$r.out) $(grep -h '^(tier-stats' $OUT/o/$n.jsg.r$r.out | tail -1)" | tee -a $OUT/log.txt
        # a routed run that fails (rc!=0, e.g. a py_call exception), prints no tier-stats, or prints an empty round
        # (no answer matched) has no trustworthy answers: fall back to the 1a path, tagged jsg-fail
        if [ "$1" != 0 ] || ! grep -q '^(tier-stats' $OUT/o/$n.jsg.r$r.out || grep -q '^()$' $OUT/o/$n.jsg.r$r.out; then jfail=1; break; fi; r=$((r+1)); done
      [ $jfail = 0 ] && continue
      echo "ROUTE $n jsg-fail rc=$1 why=$(grep -v '^$' $OUT/o/$n.jsg.r$r.err | tail -1 | tr ' ' '_' | cut -c1-80) -> 1a path" | tee -a $OUT/log.txt
    else
    echo "ROUTE $n jsg-decline why=$(tail -1 $OUT/o/$n.jsg.log | tr ' ' '_' | cut -c1-80)" | tee -a $OUT/log.txt
    fi
  fi
  # ---- cold ledger (once): signature MISS (python exporter), HIT, in-process C export, proofs, gen, capture
  s=$(now); r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt); t_miss=$(ms $s)
  set -- $r; [ "$1" = MISS ] || echo "WARN $n first lookup was $1"; DAG=$3; MAP=$4; exp_ms=$5
  s=$(now); r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt); t_hit=$(ms $s); set -- $r; hit_in=$5
  s=$(now); r=$($TCC cc $X/$n.metta $CCACHE $KEYOPT); t_cmiss=$(ms $s); set -- $r; [ "$1" = MISS ] || echo "WARN $n first C lookup was $1"
  printf '!(callPredicate (Predicate (cettapack_pln_export_load "%s")))\n' $X/$n.metta > $OUT/o/$n.cexp.metta; echo '!(+ 1 1)' > $OUT/o/empty.metta
  set -- $(crun $n.cexp $OUT/o/$n.cexp.metta); cexp_rc=$1; cexp=$2; set -- $(crun empty $OUT/o/empty.metta); empty=$2
  s=$(now); python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err; t_proofs=$(ms $s)
  s=$(now); python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1; t_gen=$(ms $s)
  if [ $co = 1 ]; then cp $X/$n.metta $X/acc_$n.replay.metta; cp $X/$n.metta $X/acc_$n.route.metta; cap_rc=-; t_cap=0; t_mk=0
  else
    set -- $(crun $n.capture $X/acc_$n.capture.metta); cap_rc=$1; t_cap=$2
    s=$(now); python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.capture.out $OUT/o/$n.capexp.out > /dev/null; t_mk=$(ms $s)
    python3 $H/mk_skel.py $X/acc_$n.replay.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta > /dev/null
  fi
  $TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta >> $OUT/log.txt
  echo "COLD $n chainer_only=$co sig_miss_ms=$t_miss export_py_ms=$exp_ms sig_hit_ms=$t_hit sig_hit_inner_ms=$hit_in csig_miss_ms=$t_cmiss cexport_run_ms=$cexp cexport_rc=$cexp_rc empty_run_ms=$empty proofs_ms=$t_proofs gen_ms=$t_gen capture_ms=$t_cap capture_rc=$cap_rc mkreplay_ms=$t_mk" | tee -a $OUT/log.txt
  # ---- warm rounds
  r=1; while [ $r -le $RUNS ]; do
    if [ $co = 1 ]; then ARMS="plain replay"; else ARMS="plain replay route skel load"; fi
    [ $((r % 2)) = 0 ] && ARMS=$(echo $ARMS | tr ' ' '\n' | tac | tr '\n' ' ')
    for a in $ARMS; do
      f=$X/acc_$n.$a.metta; [ $a = plain ] && f=$X/$n.metta
      sst=-; if [ $a = replay ] && [ -f $KEEP/$n ]; then
        # v3.2 fix (a): pre-check for files the router keeps on the chainer. Shell builtins only, no process. Running the
        # original file is correct whatever the key, so a stale marker can only cost speed, never output. Edited file -> full check.
        # cost: 1000 pre-checks inside one timer pair (two `date` spawns cost 20-40 ms here, far more than the check)
        s=$(now); i=0; while [ $i -lt 1000 ]; do [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; i=$((i+1)); done; kus=$(ms $s)
        if [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; then sst=KEEP; f=$X/$n.metta; fi; vs=0; echo "${sst} keep-marker us_per_check=$kus" > $OUT/o/$n.r$r.sig
      fi
      if [ $a = replay ] && [ "$sst" != KEEP ]; then s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $f); vs=$(ms $s); sst=${cr%% *}; echo "$cr" > $OUT/o/$n.r$r.sig; [ "$sst" = HIT ] || f=$X/$n.metta; elif [ $a != replay ]; then vs=0; fi
      set -- $(crun $n.$a.r$r $f); [ $a = replay ] && { rp1=$2; vs1=$vs; sst1=$sst; }; echo "$n $a r$r rc=$1 ms=$2 sig_ms=$vs lines=$(wc -l < $OUT/o/$n.$a.r$r.out) sigst=$sst$([ "$sst" = KEEP ] && echo " keep_us=$kus")" | tee -a $OUT/log.txt
    done
    g=FAIL; cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.replay.r$r.out && [ "$(grep "^$n plain r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" = "$(grep "^$n replay r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" ] && g=PASS
    c=-; [ -f $OUT/o/$n.capexp.out ] && { cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.capexp.out && c=EQ || c=DIFF; }
    echo "GATE $n r$r replay_vs_plain=$g capture_expanded_vs_plain=$c" | tee -a $OUT/log.txt
    # v3.2 fix (a): after round 1 the router decides (same rules as summ.py: gate, capture, key HIT, cost, native answer).
    # Files kept on the chainer get a keep marker; later rounds take the builtin pre-check instead of the t_cc process.
    if [ $r = 1 ]; then keep=0; [ $g = PASS ] || keep=1; [ "$c" = DIFF ] && keep=1; [ $co = 1 ] && keep=1; [ "$sst1" = HIT ] || keep=1
      [ "${t_cap:-0}" -gt 0 ] 2>/dev/null && [ $((rp1+vs1)) -ge $t_cap ] && keep=1; [ "${t_cap:-0}" = 0 ] && keep=1
      grep -Eq 'kept 0( |$)|queries 0( |$)' $OUT/o/$n.gen.log && keep=1
      if [ $keep = 1 ]; then mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after r1 (chainer)" | tee -a $OUT/log.txt; fi
    fi
    r=$((r+1))
  done
done
echo ACCEPT_DONE | tee -a $OUT/log.txt
