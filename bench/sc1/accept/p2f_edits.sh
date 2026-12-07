#!/bin/sh
# p2f edit-set harness (t-2026-12-07-cettapack-sc-p2f-edit-capture-skip, order Do 2/3).
# usage: p2f_edits.sh OUT WORKLOAD ID...   env: IMG, TCC, FE_CHECK (required); ARMS (default "p2e p2f"); P2F_FORCE (1: the
#        p2f arm runs with P2F_FORCE_MISMATCH set for this program); RUNS_AFTER (0: cold path only; N: also probation and
#        N warm rounds in the p2f arm, to show HITs only after EQ)
# IMG must be an image used only for edits (examples/W.metta is overwritten with each version; the original is kept as
# W.metta.orig and restored at the end), so the program keeps its name (deny lists, chainer_only list).
# For WORKLOAD W the program examples/W.metta is the live program: its base version goes through the
# P2F router once (P2E cold path: capture, background verification EQ, lineage recorded). Then for each edit ID
# (bench/sc-inc/edits.py apply W ID) the edited text becomes the program's next version and each arm starts from a copy of
# the base state (cache, lineage) and answers the key MISS:
#   p2e: accept_p2e.sh (the P2E cold path: capture run)          P2E_COLD_ONLY=1
#   p2f: accept_p2f.sh P2F_EDIT=1 (covered: no capture run)      P2E_COLD_ONLY=1 unless RUNS_AFTER > 0
# Arms alternate order per edit. Each arm's log is OUT/eID.ARM/log.txt (COLD, VERIFY, PENDINGPROBE lines).
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd)
OUT=${1:?out}; W=${2:?workload}; shift 2; mkdir -p $OUT; OUT=$(cd $OUT && pwd)
X=$IMG/examples; N=$W; ARMS=${ARMS:-p2e p2f}
export SCX=$X/
[ -f $X/$W.metta.orig ] || cp $X/$W.metta $X/$W.metta.orig
mkdir -p $OUT/basesrc; cp $X/$W.metta.orig $OUT/basesrc/$W.metta; export SCX=$OUT/basesrc/   # edits.py reads the base text here
log() { echo "$(date -u +%T) $*" | tee -a $OUT/run.log; }
cp $X/$W.metta.orig $X/$N.metta
log "base $W head=$(git -C $ROOT rev-parse --short HEAD) dirty=$(git -C $ROOT status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1 /proc/loadavg)"
if [ ! -f $OUT/base/ccache/p2f/$N/rec/flags.txt ]; then
  rm -rf $OUT/base; P2F_EDIT=1 P2E_COLD_ONLY=1 RUNS=0 sh $H/accept_p2f.sh $OUT/base $N > $OUT/base.out 2>&1
  log "base rc=$? $(grep '^COLD ' $OUT/base/log.txt | sed 's/.*cold_wall_ms=\([0-9]*\).*verify_state=\([A-Z]*\).*/cold_wall_ms=\1 verify=\2/') $(grep '^LINEAGE' $OUT/base/o/$N.vlog)"
fi
[ -f $OUT/base/ccache/p2f/$N/rec/flags.txt ] || { log "NO_LINEAGE for $W: base not verified EQ"; exit 1; }
k=0
for id in "$@"; do
  python3 $ROOT/bench/sc-inc/edits.py apply $W $id $X/$N.metta || { log "e$id apply failed"; continue; }
  touch $X/$N.metta; cp $X/$N.metta $OUT/e$id.src.metta
  A=$ARMS; [ $((k % 2)) = 1 ] && A=$(echo $ARMS | tr ' ' '\n' | tac | tr '\n' ' ')
  for arm in $A; do
    O=$OUT/e$id.$arm; rm -rf $O; cp -a $OUT/base $O; rm -f $O/log.txt
    if [ $arm = p2e ]; then P2E_COLD_ONLY=1 sh $H/accept_p2e.sh $O $N > $O.out 2>&1; rc=$?
    else
      FM=""; [ "${P2F_FORCE:-0}" = 1 ] && FM=$N
      if [ "${RUNS_AFTER:-0}" -gt 0 ]; then P2F_EDIT=1 P2F_FORCE_MISMATCH=$FM RUNS=$RUNS_AFTER sh $H/accept_p2f.sh $O $N > $O.out 2>&1; rc=$?
      else P2F_EDIT=1 P2F_FORCE_MISMATCH=$FM P2E_COLD_ONLY=1 sh $H/accept_p2f.sh $O $N > $O.out 2>&1; rc=$?; fi
    fi
    mkdir -p $O/x; for f in $X/acc_$N.*.log $X/acc_$N.replay.metta $X/acc_$N.*.json; do [ -f $f ] && cp $f $O/x/; done
    log "e$id $arm rc=$rc $(grep '^COLD ' $O/log.txt | tail -1 | sed 's/.*\( p2f=[^ ]*\).*\( p2f_why=[^ ]*\).*\(cold_wall_ms=[0-9]*\).*\(verify_state=[A-Z]*\).*/\1\2 \3 \4/')"
  done
  k=$((k+1))
done
cp $X/$W.metta.orig $X/$N.metta
log DONE
