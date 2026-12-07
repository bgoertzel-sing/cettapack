#!/bin/sh
# p4a_serve.sh (P4A, t-2026-12-07-cettapack-sc-p4a-w2-intervals): the opt-in native answer path for a program whose pack
# declares a full-closure observation contract (order item 1; docs/p4a-w2-intervals.md section 2).
# usage: p4a_serve.sh PROGRAM CACHE
# env:   P4A_W2=1      the opt-in; unset or anything else: the chainer runs the program, exactly as without P4A
#        IMG           image (cetta, tv_formulas.metta); TCC: t_cc built from this tree; P4A_KERNEL: pln_kernel4
#        P4A_FORCE_BADCERT=1  test only: the emitted certificate's first interval answer is narrowed 1 ulp and re-hashed
#                      before the replay (the replay must reject it; then no put, and the next request is cold again)
#        P4A_VERIFY    bg (default: the answer is printed, the certificate is emitted and replayed in the background at
#                      nice 19, put only on ACCEPT) | fg (verify before returning) | off (never put: every request cold)
# The program's override (PROGRAM without .metta + .decl) must declare
#        contract observation:full-closure-tv                        (exact full-closure TV per query), or
#        contract observation:full-closure-interval + eps_s E + eps_c E  (a certified interval containing it)
# otherwise the chainer runs. Key lookup: t_cc cc --decl --require <that contract> --use closed --replay CACHE/p4a/NAME.cert.json
# HIT  = signature hit and the accepted certificate of this pack: pln_kernel4 answers (one observation line per query).
# MISS = the C export builds the pack; pln_kernel4 answers; then the verification: the exact oracle (p4a_oracle.py), the
#        certificate (p3a_emit.py) and its replay (p3a_replay.py, --coverage all); ACCEPT -> put. REFUSED/ERR: the chainer.
# The observation is the per-query full-closure answer; proofs and the program's other prints are not part of it.
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd)
PROG=$1; CACHE=$2; NAME=$(basename $PROG .metta); OVR=${PROG%.metta}.decl
chainer() { cd $IMG && exec env CETTA_PETTA_SEARCH_MACHINE=1 ./cetta --lang petta --profile extended --space-engine native $PROG; }
[ "${P4A_W2:-0}" = 1 ] || chainer
REQ=; [ -f $OVR ] && REQ=$(sed -n 's/^contract[ 	]*\(observation:full-closure-[a-z]*\)[ 	]*$/\1/p' $OVR | tail -1)
case "$REQ" in observation:full-closure-tv|observation:full-closure-interval) ;; *) chainer;; esac
ES=$(sed -n 's/^eps_s[ 	]*\([^ 	]*\).*/\1/p' $OVR | tail -1); EC=$(sed -n 's/^eps_c[ 	]*\([^ 	]*\).*/\1/p' $OVR | tail -1)
mkdir -p $CACHE/p4a; CERT=$CACHE/p4a/$NAME.cert.json; O=$CACHE/p4a/$NAME
DENY=${P4A_DENY:-$CACHE/p4a/deny.txt}; [ -f $DENY ] || cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $DENY
REG=$ROOT/bench/sc1/contracts/registry.txt; TV=$IMG/tv_formulas.metta
KEYOPT="--kernel $IMG/cetta --chainer $IMG --tvlib $TV --deny $DENY --decl $REG --require $REQ --use closed"
set -- $($TCC cc $PROG $CACHE $KEYOPT --replay $CERT); st=${1:-ERR}; DAG=${5:-}; E=$(dirname "$DAG")
if [ $REQ = observation:full-closure-tv ]; then set -- --serve-tv; else set -- --serve-iv $ES $EC; fi
case $st in
  HIT) exec $P4A_KERNEL $DAG $E/kb.map "$@" ;;
  MISS|NOREPLAY) ;;
  *) chainer ;;
esac
$P4A_KERNEL $DAG $E/kb.map "$@" > $O.served.out || chainer
cat $O.served.out
verify() {
  python3 $H/p4a_oracle.py served $O.served.out $O.served.json > /dev/null
  python3 $H/p4a_oracle.py oracle $P4A_KERNEL $DAG $E/kb.map $O.oracle.json $O.oracle.tsv > /dev/null
  if [ $REQ = observation:full-closure-interval ]; then
    em=$(python3 $ROOT/bench/sc1/cert/p3a_emit.py --tcert $P4A_KERNEL --tcert-mode exact --p4a-kernel $P4A_KERNEL --p4a-eps "$ES $EC" --registry $REG --override $OVR --tvlib $TV --entry $E --program $PROG --name $NAME --served-iv $O.served.json --oracle $O.oracle.json --out $E/p4a.cert.json 2>&1 | tail -1)
  else
    em=$(python3 $ROOT/bench/sc1/cert/p3a_emit.py --tcert $P4A_KERNEL --tcert-mode exact --registry $REG --override $OVR --tvlib $TV --entry $E --program $PROG --name $NAME --served-iv $O.served.json --oracle $O.oracle.json --out $E/p4a.cert.json 2>&1 | tail -1)
  fi
  [ "${P4A_FORCE_BADCERT:-0}" = 1 ] && em="$em FORCED_BADCERT $(python3 $H/p4a_corrupt.py $E/p4a.cert.json)"
  rp=$(python3 $ROOT/bench/sc1/cert/p3a_replay.py $E/p4a.cert.json --entry $E --registry $REG --override $OVR --tvlib $TV --coverage all 2>&1 | tail -1)
  case "$rp" in "P3A_REPLAY ACCEPT"*) cp $E/p4a.cert.json $CERT.tmp && mv $CERT.tmp $CERT && $TCC put $PROG $CACHE $KEYOPT --replay $CERT > /dev/null; v=ACCEPT;; *) v=REJECT;; esac
  echo "P4A_VERIFY $NAME $v contract=$REQ | $em | $rp" >> $O.vlog; }
case ${P4A_VERIFY:-bg} in
  fg) verify ;;
  bg) ( renice -n 19 $$ > /dev/null 2>&1; verify ) > /dev/null 2>&1 & ;;
  *) ;;
esac
