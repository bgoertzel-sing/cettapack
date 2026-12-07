#!/bin/sh
# p2d (t-2026-12-06-cettapack-sc-p2d-cold-side-effects): the 1a router with the cold path as one run, plus the P2C warm
# acceptance rounds (same arms, gate, keep rule and log format as accept.sh, so summ_p2d.py and p2c_served.py read it).
# usage: accept_p2d.sh OUTDIR NAME...   env: RUNS (3), IMG, TCC, TMO (1200 s per run), P2D_COLD_VERIFY (par|struct)
# Cold path on a key MISS (order item 1):
#   1. key: t_cc cc = C signature + in-process C export of dag/map into the cache entry (replaces the python sigcache
#      export; the dag/map are byte-equal to export_kb3.py's, checked per file below, outside the timed path)
#   2. proof_proto2.py, gen_lazy.py on that dag/map
#   3. the capture program runs in place of the plain program (par: the plain program runs concurrently from the start
#      of the miss, as the reference for the gate; struct: no plain run unless a structural check fails)
#   4. mk_replay.py builds the replay and the expanded capture stdout from that one run
#   5. p2d_coldgate.py: structural checks, and (par) expanded stdout == plain stdout byte for byte with equal exit status.
#      Pass: the expanded capture stdout is printed as the program's output. Fail: the plain output is printed (struct
#      mode runs the plain program now, a second run) and the failure is logged (COLDGATE line, KEEP marker: the replay is
#      never used for a program whose cold gate failed).
#   6. t_cc put (replay sha into the cache entry)
# Warm rounds: as accept.sh. Keep rule after round 1: gate, expanded capture vs plain, key HIT, native answer, and P2C's
# cost rule (round-1 replay + key check >= capture time -> keep), with the capture time capped by the round-1 plain time
# so that running the plain program concurrently with the capture can never loosen it.
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
OUT=${1:?outdir}; shift; mkdir -p $OUT/o; OUT=$(cd $OUT && pwd); RUNS=${RUNS:-3}; TMO=${TMO:-1200}; VERIFY=${P2D_COLD_VERIFY:-par}
IMG=${IMG:?image}; X=$IMG/examples
EXP=$ROOT/bench/s1/kernel/export_kb3.py; KERN=$IMG/cetta; CACHE=$OUT/cache; CCACHE=$OUT/ccache; KEEP=$OUT/ccache/keep; TV=$IMG/tv_formulas.metta
TCC=${TCC:?t_cc}; KEYOPT="--kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt"
# P2D_MEMO: one component-id memo for all programs (a live router has one cache; the cetta binary and the chainer image
# are then hashed once, not once per program). Unset: per-OUTDIR memo, as accept.sh.
[ -n "${P2D_MEMO:-}" ] && KEYOPT="$KEYOPT --memo $P2D_MEMO"
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
now() { date +%s%N; }
ms() { echo $(( ($(now)-$1)/1000000 )); }
crun() { # crun TAG FILE -> rc ms into $OUT/o/TAG.{out,err}
  s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $2 > $OUT/o/$1.out 2> $OUT/o/$1.err); rc=$?
  echo "$rc $(ms $s)"; }
CO=$(grep -v '^#' $ROOT/bench/s2/inproc/chainer_only.txt)
echo "# accept_p2d.sh $(date -u +%FT%TZ) host=$(hostname) nproc=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg) RUNS=$RUNS verify=$VERIFY cetta=$(sha256sum $KERN | cut -c1-16) tcc=$(sha256sum $TCC | cut -c1-16) head=$(git -C $ROOT rev-parse --short HEAD) dirty=$(git -C $ROOT status --porcelain | grep -v '^??' | wc -l)" | tee -a $OUT/log.txt
for n in "$@"; do
  co=0; for c in $CO; do [ $c = $n ] && co=1; done
  # ---------------- cold path (key MISS), one run ----------------
  s0=$(now)
  if [ $VERIFY = par ]; then (s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $X/$n.metta > $OUT/o/$n.coldplain.out 2> $OUT/o/$n.coldplain.err); echo "$? $(ms $s)" > $OUT/o/$n.coldplain.rcms) & PP=$!; fi
  s=$(now); r=$($TCC cc $X/$n.metta $CCACHE $KEYOPT); t_key=$(ms $s); set -- $r; kst=$1
  [ "$kst" = MISS ] || echo "WARN $n first C lookup was $kst"
  DAG=$5; MAP=$(dirname $DAG)/kb.map; exp_c=$(echo $r | sed 's/.*export_ms=\([0-9.]*\).*/\1/'); sig_c=$(echo $r | sed 's/.*sig_ms=\([0-9.]*\).*/\1/')
  s=$(now); python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $OUT/o/$n.proto2.out 2> $OUT/o/$n.proto2.err; t_proofs=$(ms $s)
  s=$(now); P2D_IMG=$IMG python3 $SC1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $OUT/o/$n.proto2.out $X/acc_$n > $OUT/o/$n.gen.log 2>&1; t_gen=$(ms $s)
  if [ $co = 1 ]; then
    # chainer-only workload: the routed file is the program itself; the cold run is the plain run
    cp $X/$n.metta $X/acc_$n.replay.metta; cp $X/$n.metta $X/acc_$n.route.metta; set -- $(crun $n.capture $X/$n.metta); cap_rc=$1; t_cap=$2; t_mk=0; mk_rc=0
    cp $OUT/o/$n.capture.out $OUT/o/$n.capexp.out
  else
    set -- $(crun $n.capture $X/acc_$n.capture.metta); cap_rc=$1; t_cap=$2
    s=$(now); python3 $SC1/lazy/mk_replay.py $X/acc_$n $OUT/o/$n.capture.out $OUT/o/$n.capexp.out > $OUT/o/$n.mk.log 2>&1; mk_rc=$?; t_mk=$(ms $s)
    python3 $H/mk_skel.py $X/acc_$n.replay.metta $X/acc_$n.skel.metta $X/acc_$n.load.metta > /dev/null 2>&1
  fi
  pl_ms=-; pl_rc=-; t_wait=0
  if [ $VERIFY = par ]; then s=$(now); wait $PP; t_wait=$(ms $s); set -- $(cat $OUT/o/$n.coldplain.rcms); pl_rc=$1; pl_ms=$2
    s=$(now); g=$(python3 $H/p2d_coldgate.py $n $X/$n.metta $OUT/o/$n.capture.out $cap_rc $mk_rc $OUT/o/$n.capexp.out $OUT/o/$n.cold.out $OUT/o/$n.coldplain.out $pl_rc); grc=$?; t_gate=$(ms $s)
  else s=$(now); g=$(python3 $H/p2d_coldgate.py $n $X/$n.metta $OUT/o/$n.capture.out $cap_rc $mk_rc $OUT/o/$n.capexp.out $OUT/o/$n.cold.out); grc=$?; t_gate=$(ms $s)
    if [ $grc != 0 ]; then set -- $(crun $n.coldplain $X/$n.metta); pl_rc=$1; pl_ms=$2; cp $OUT/o/$n.coldplain.out $OUT/o/$n.cold.out; g="$g second_run_ms=$pl_ms"; fi
  fi
  t_cold=$(ms $s0)
  s=$(now); $TCC put $X/$n.metta $CCACHE $KEYOPT --replay $X/acc_$n.replay.metta >> $OUT/log.txt; t_put=$(ms $s)
  echo "$g" | tee -a $OUT/log.txt
  if [ $grc != 0 ]; then mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after cold (cold gate)" | tee -a $OUT/log.txt; fi
  echo "COLD $n chainer_only=$co verify=$VERIFY key_miss_ms=$t_key key_sig_inner_ms=$sig_c cexport_inner_ms=$exp_c proofs_ms=$t_proofs gen_ms=$t_gen capture_ms=$t_cap capture_rc=$cap_rc mkreplay_ms=$t_mk mkreplay_rc=$mk_rc plain_cold_ms=$pl_ms plain_cold_rc=$pl_rc plain_wait_ms=$t_wait gate_ms=$t_gate put_ms=$t_put cold_wall_ms=$t_cold" | tee -a $OUT/log.txt
  # evidence only (untimed): the C export equals the python export_kb3.py export used by P2C
  r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $CACHE --exporter $EXP --kernel $KERN --chainer $IMG --tvlib $TV --deny $OUT/deny.txt); set -- $r
  e=EQ; cmp -s $3 $DAG || e=DIFF_DAG; cmp -s $4 $MAP || e="$e DIFF_MAP"; echo "EXPORTCMP $n c_vs_py=$e" | tee -a $OUT/log.txt
  # ---------------- warm rounds (as accept.sh) ----------------
  r=1; while [ $r -le $RUNS ]; do
    if [ $co = 1 ]; then ARMS="plain replay"; else ARMS="plain replay route skel load"; fi
    [ $((r % 2)) = 0 ] && ARMS=$(echo $ARMS | tr ' ' '\n' | tac | tr '\n' ' ')
    for a in $ARMS; do
      f=$X/acc_$n.$a.metta; [ $a = plain ] && f=$X/$n.metta
      sst=-; if [ $a = replay ] && [ -f $KEEP/$n ]; then
        s=$(now); i=0; while [ $i -lt 1000 ]; do [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; i=$((i+1)); done; kus=$(ms $s)
        if [ -f $KEEP/$n ] && [ ! $X/$n.metta -nt $KEEP/$n ]; then sst=KEEP; f=$X/$n.metta; fi; vs=0; echo "${sst} keep-marker us_per_check=$kus" > $OUT/o/$n.r$r.sig
      fi
      if [ $a = replay ] && [ "$sst" != KEEP ]; then s=$(now); cr=$($TCC cc $X/$n.metta $CCACHE $KEYOPT --replay $f); vs=$(ms $s); sst=${cr%% *}; echo "$cr" > $OUT/o/$n.r$r.sig; [ "$sst" = HIT ] || f=$X/$n.metta; elif [ $a != replay ]; then vs=0; fi
      set -- $(crun $n.$a.r$r $f); [ $a = replay ] && { rp1=$2; vs1=$vs; sst1=$sst; }; [ $a = plain ] && pl1=$2
      echo "$n $a r$r rc=$1 ms=$2 sig_ms=$vs lines=$(wc -l < $OUT/o/$n.$a.r$r.out) sigst=$sst$([ "$sst" = KEEP ] && echo " keep_us=$kus")" | tee -a $OUT/log.txt
    done
    g=FAIL; cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.replay.r$r.out && [ "$(grep "^$n plain r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" = "$(grep "^$n replay r$r " $OUT/log.txt | tail -1 | sed 's/.*rc=\([0-9]*\).*/\1/')" ] && g=PASS
    c=-; [ -f $OUT/o/$n.capexp.out ] && { cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.capexp.out && c=EQ || c=DIFF; }
    p=-; [ -f $OUT/o/$n.cold.out ] && { cmp -s $OUT/o/$n.plain.r$r.out $OUT/o/$n.cold.out && p=EQ || p=DIFF; }
    echo "GATE $n r$r replay_vs_plain=$g capture_expanded_vs_plain=$c cold_printed_vs_plain=$p" | tee -a $OUT/log.txt
    if [ $r = 1 ]; then keep=0; [ $g = PASS ] || keep=1; [ "$c" = DIFF ] && keep=1; [ $co = 1 ] && keep=1; [ "$sst1" = HIT ] || keep=1
      ref=$t_cap; [ "$pl1" -lt "$ref" ] 2>/dev/null && ref=$pl1
      [ "${t_cap:-0}" -gt 0 ] 2>/dev/null && [ $((rp1+vs1)) -ge $ref ] && keep=1; [ "${t_cap:-0}" = 0 ] && keep=1
      grep -Eq 'kept 0( |$)|queries 0( |$)' $OUT/o/$n.gen.log && keep=1
      echo "COSTREF $n capture_ms=$t_cap plain_r1_ms=$pl1 ref_ms=$ref replay_plus_key_ms=$((rp1+vs1))" | tee -a $OUT/log.txt
      if [ $keep = 1 ] && [ ! -f $KEEP/$n ]; then mkdir -p $KEEP; touch $KEEP/$n; echo "KEEP $n after r1 (chainer)" | tee -a $OUT/log.txt; fi
    fi
    r=$((r+1))
  done
done
echo ACCEPT_DONE | tee -a $OUT/log.txt
