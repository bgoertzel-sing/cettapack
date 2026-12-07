#!/bin/sh
# p2g lineage harness (t-2026-12-07-cettapack-sc-p2g-edit-fixes, order Do 1-3).
# usage: p2g_chain.sh OUT W K     env: IMG (an image used only for edits: examples/W.metta is overwritten with each version and
#        restored from W.metta.orig at the end), TCC, FE_CHECK (required); RUNS_AFTER (3: probation + N warm rounds in the p2g
#        arm; 0: cold path only), P2E_ARM_VERSIONS (versions that also get a p2e arm; default all), NB (2: broken-program edits
#        measured from the base), MAXTRY (40: candidates tried per step), WORKCHECK (1: plain run per candidate; 0: skip it,
#        classify after the fact from the verification run's rc), WARMN (3: warm replay runs per replay), TMO
# The program W goes through the P2F router (accept_p2f.sh, P2F_EDIT=1, P2G fixes at their defaults) once as the base (no
# lineage yet: P2E cold path, capture, verification EQ, lineage). Then K successive covered edits (p2g_editgen.py rule): version
# k = version k-1 minus the next candidate form that fe_check calls covered against version k-1's lineage record and whose plain
# run exits 0. Each version runs, in alternating order:
#   p2e  accept_p2e.sh on a copy of the state before the version (P2E cold path: capture run), P2E_COLD_ONLY=1
#   p2g  accept_p2f.sh P2F_EDIT=1 in the persistent state dir (the lineage: served from version k-1's stored capture),
#        RUNS=RUNS_AFTER (probation + warm rounds: routing per round)
# after each arm, its replay file is timed WARMN times (warm replay: what a HIT serves): p2e's capture-built replay; p2g's put
# replay (the rebuilt-capture replay when REBUILD ok) and p2g's synthesized answer replay (what P2F stored and served).
# nsha in warm.tsv: sha256 of the replay with the arm's own state dir replaced by STATE (the replay names its export files by
# absolute path), so a p2g put replay rebuilt from a full capture can be compared with p2e's capture-built replay.
# Logs: OUT/run.log, OUT/gen.tsv (every candidate: verdicts), OUT/vK.ARM/ (log.txt, o/ small files), OUT/warm.tsv.
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd)
OUT=${1:?out}; W=${2:?workload}; K=${3:?K}; mkdir -p $OUT; OUT=$(cd $OUT && pwd)
X=$IMG/examples; TMO=${TMO:-1200}; RA=${RUNS_AFTER:-3}; NB=${NB:-2}; MAXTRY=${MAXTRY:-40}; WC=${WORKCHECK:-1}; WN=${WARMN:-3}
[ -f $X/$W.metta.orig ] || cp $X/$W.metta $X/$W.metta.orig
ORIG=$OUT/orig.metta; cp $X/$W.metta.orig $ORIG
log() { echo "$(date -u +%T) $*" | tee -a $OUT/run.log; }
now() { date +%s%N; }
plain() { s=$(now); (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout $TMO ./cetta --lang petta --profile extended --space-engine native $1 > $2.out 2> $2.err); rc=$?; echo "$rc $(( ($(now)-s)/1000000 ))"; }
warm() { # warm ARM VERSION LABEL FILE: time FILE (a replay of the current version, run from examples/ as acc_W.replay.metta) WN times
  wa=$1; wv=$2; wl=$3; wf=$4
  cp $X/acc_$W.replay.metta $OUT/.warm_keep 2>/dev/null; [ "$wf" = $X/acc_$W.replay.metta ] || cp $wf $X/acc_$W.replay.metta
  ms=""; rcs=""; i=0; while [ $i -lt $WN ]; do set -- $(plain $X/acc_$W.replay.metta $OUT/.warm); rcs="$rcs$1"; ms="$ms $2"; i=$((i+1)); done
  med=$(echo $ms | tr ' ' '\n' | sort -n | awk '{a[NR]=$1} END {print a[int((NR+1)/2)]}')
  eq=-; [ -f $OUT/$wv.$wa/plain.ref ] && { cmp -s $OUT/.warm.out $OUT/$wv.$wa/plain.ref && eq=EQ || eq=DIFF; }
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $W $wv $wa $wl $med "$(echo $ms | tr ' ' ,)" "rc=$rcs out_vs_plain=$eq sha=$(sha256sum $X/acc_$W.replay.metta | cut -c1-16) nsha=$(sed "s#$WST#STATE#g" $X/acc_$W.replay.metta | sha256sum | cut -c1-16)" >> $OUT/warm.tsv
  cp $OUT/.warm_keep $X/acc_$W.replay.metta 2>/dev/null; true; }
snap() { # snap STATEDIR DEST: the arm's log and the small per-program files (no large outputs)
  mkdir -p $2/o $2/x; mv $1/log.txt $2/log.txt 2>/dev/null
  for f in $1/o/$W.*; do case $f in *.linsnap|*.geninc.ref) continue;; esac; [ -f $f ] || continue
    sz=$(stat -c %s $f); [ $sz -le 2000000 ] && cp $f $2/o/ || echo "$(basename $f) $sz $(sha256sum $f | cut -c1-16)" >> $2/o/LARGE.txt; done
  for f in $X/acc_$W.*.log $X/acc_$W.*.json; do [ -f $f ] && cp $f $2/x/; done
  [ -f $1/o/$W.coldplain.out ] && cp $1/o/$W.coldplain.out $2/plain.ref 2>/dev/null; true; }
runarm() { # runarm ARM VERSION
  if [ $1 = p2e ]; then O=$OUT/$2.p2e.state; rm -rf $O; cp -a $S $O; rm -f $O/log.txt
    P2E_COLD_ONLY=1 sh $H/accept_p2e.sh $O $W > $OUT/$2.p2e.out 2>&1; rc=$?; snap $O $OUT/$2.p2e
    WST=$O; warm p2e $2 capture_replay $X/acc_$W.replay.metta; rm -rf $O
  else if [ $RA = 0 ]; then CO="P2E_COLD_ONLY=1"; else CO=""; fi
    env P2F_EDIT=1 RUNS=$RA $CO P2G_GENINC_CHECK=1 sh $H/accept_p2f.sh $S $W > $OUT/$2.p2g.out 2>&1; rc=$?; snap $S $OUT/$2.p2g
    WST=$S; warm p2g $2 put_replay $X/acc_$W.replay.metta
    [ -f $S/o/$W.synth.replay.metta ] && warm p2g $2 synth_replay $S/o/$W.synth.replay.metta; fi
  log "$2 $1 rc=$rc $(grep '^COLD ' $OUT/$2.$1/log.txt | tail -1 | sed 's/.*\( p2f=[^ ]*\).*\( p2f_why=[^ ]*\).*\(capture_rc=[^ ]*\).*\(plain_cold_rc=[^ ]*\).*\(cold_wall_ms=[0-9]*\).*\(verify_state=[A-Z]*\).*/\1\2 \3 \4 \5 \6/') $(grep '^COLD ' $OUT/$2.$1/log.txt | tail -1 | grep -o 'p2g_rebuild=[^ ]* p2g_rebuild_ms=[^ ]* p2g_put_src=[^ ]*') $(grep '^FINAL ' $OUT/$2.$1/log.txt | tail -1)"; }
S=$OUT/state
log "chain $W K=$K head=$(git -C $ROOT rev-parse --short HEAD) dirty=$(git -C $ROOT status --porcelain | grep -v '^??' | wc -l) RUNS_AFTER=$RA WORKCHECK=$WC load=$(cut -d' ' -f1 /proc/loadavg)"
python3 $H/p2g_editgen.py list $W $ORIG > $OUT/cands.txt
printf 'workload\tstep\tform\tkind\tfe\tplain_rc\tplain_ms\tverdict\n' > $OUT/gen.tsv
[ -f $OUT/warm.tsv ] || printf 'workload\tversion\tarm\treplay\tmedian_ms\truns_ms\tinfo\n' > $OUT/warm.tsv
# ---- v0: the base ----
cp $ORIG $X/$W.metta; touch $X/$W.metta
if [ ! -f $S/ccache/p2f/$W/rec/flags.txt ]; then rm -rf $S; P2F_EDIT=1 P2E_COLD_ONLY=1 RUNS=0 sh $H/accept_p2f.sh $S $W > $OUT/v0.out 2>&1
  snap $S $OUT/v0.p2g; log "v0 base $(grep '^COLD ' $OUT/v0.p2g/log.txt | sed 's/.*cold_wall_ms=\([0-9]*\).*verify_state=\([A-Z]*\).*/cold_wall_ms=\1 verify=\2/') $(grep '^LINEAGE' $OUT/v0.p2g/o/$W.vlog)"; fi
[ -f $S/ccache/p2f/$W/rec/flags.txt ] || { log "NO_LINEAGE for $W: base not verified EQ"; cp $ORIG $X/$W.metta; exit 1; }
rm -rf $OUT/base.state; cp -a $S $OUT/base.state
DEL=""; BROKEN=""; nb=0; k=1
while [ $k -le $K ]; do
  REC=$S/ccache/p2f/$W/rec; got=""; tries=0
  while read i kd; do
    case ",$DEL," in *",$i,"*) continue;; esac
    case " $BROKEN " in *" $i "*) continue;; esac
    [ $tries -ge $MAXTRY ] && break; tries=$((tries+1))
    D=$(echo "$DEL,$i" | sed 's/^,//'); python3 $H/p2g_editgen.py make $ORIG $X/$W.metta $D; touch $X/$W.metta
    fc=$($FE_CHECK check $REC $X/$W.metta 2>&1 | head -1); set -- $fc; fv=${2:-err}; [ "$fv" = covered ] || fv="not_covered:$(echo "$fc" | sed -n 's/.*reason=\([^ ]*\).*/\1/p')"
    prc=-; pms=-; v=reject_not_covered
    if [ "$fv" = covered ]; then
      if [ $WC = 1 ]; then set -- $(plain $X/$W.metta $OUT/.cand); prc=$1; pms=$2
        if [ $prc = 0 ]; then v=working; else v=broken; fi
      else v=working_unchecked; fi
    fi
    printf '%s\tv%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $W $k $i $kd "$fv" $prc $pms $v >> $OUT/gen.tsv
    if [ $v = broken ]; then [ $nb -lt $NB ] && [ -z "$DEL" ] && { BROKEN="$BROKEN $i"; nb=$((nb+1)); }; continue; fi
    case $v in working*) got=$i; break;; esac
  done < $OUT/cands.txt
  [ -n "$got" ] || { log "v$k: no covered working candidate in $tries tries (stop)"; break; }
  DEL=$(echo "$DEL,$got" | sed 's/^,//'); python3 $H/p2g_editgen.py make $ORIG $X/$W.metta $DEL; touch $X/$W.metta; cp $X/$W.metta $OUT/v$k.src.metta
  log "v$k deleted=$DEL (form $got) tries=$tries"
  ARMS="p2e p2g"; [ $((k % 2)) = 0 ] && ARMS="p2g p2e"
  if [ -n "${P2E_ARM_VERSIONS:-}" ]; then case " $P2E_ARM_VERSIONS " in *" $k "*) ;; *) ARMS=p2g;; esac; fi
  for a in $ARMS; do runarm $a v$k; done
  k=$((k+1))
done
# ---- broken-program edits (covered by fe_check, but the plain run exits non-zero), each from the base, cold path only ----
for i in $BROKEN; do
  python3 $H/p2g_editgen.py make $ORIG $X/$W.metta $i; touch $X/$W.metta; cp $X/$W.metta $OUT/b$i.src.metta
  for a in p2e p2g; do O=$OUT/b$i.$a.state; rm -rf $O; cp -a $OUT/base.state $O; rm -f $O/log.txt
    if [ $a = p2e ]; then P2E_COLD_ONLY=1 sh $H/accept_p2e.sh $O $W > $OUT/b$i.$a.out 2>&1; rc=$?
    else P2F_EDIT=1 P2E_COLD_ONLY=1 sh $H/accept_p2f.sh $O $W > $OUT/b$i.$a.out 2>&1; rc=$?; fi
    snap $O $OUT/b$i.$a; rm -rf $O
    log "broken b$i $a rc=$rc $(grep '^COLD ' $OUT/b$i.$a/log.txt | tail -1 | sed 's/.*\( p2f=[^ ]*\).*\(capture_rc=[^ ]*\).*\(plain_cold_rc=[^ ]*\).*\(cold_wall_ms=[0-9]*\).*\(verify_state=[A-Z]*\).*/\1 \2 \3 \4 \5/')"
  done
done
cp $ORIG $X/$W.metta; rm -f $OUT/.warm* $OUT/.cand*
log DONE
