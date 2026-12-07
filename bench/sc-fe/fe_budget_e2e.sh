#!/bin/sh
# sc-fe-followups Do 1: one reused-budget edit end to end through the 1a router (route1a.sh, CETTAPACK_FAST_EDIT=1).
# existential_residual, the KnownWitnessDisjunction query 300 -> 200 (200 is another query's budget, so the v2 rule
# called it covered). With FC = the new fe_check the router must log 'fe=full_query_budget_change...' and take the full
# 1a rebuild; its answer is compared with the plain chainer on the edited program. With FC = main's fe_check (OLD)
# the same edit goes fe_fast and its background gate verdict is shown.
# usage: fe_budget_e2e.sh WORKDIR FC_NEW FC_OLD   (env as route1a.sh: IMG, TCC; LD_LIBRARY_PATH for cetta)
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../.. && pwd); W=${1:?workdir}; FCN=${2:?}; FCO=${3:?}
IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; mkdir -p $W
python3 - "$X/" <<'PY'
import sys; X = sys.argv[1]; e = open(X + 'existential_residual.metta').read()
k = '(query 300 existentialExampleKb\n   (: $proof (KnownWitnessDisjunction fido) $tv))'; assert e.count(k) >= 1   # 2 identical queries: the first one changes
open(X + 'sci_fub_er_base.metta', 'w').write(e); open(X + 'sci_fub_er_b200.metta', 'w').write(e.replace(k, k.replace('300', '200'), 1))
PY
for v in new old; do
  FC=$FCN; [ $v = old ] && FC=$FCO; R=$W/rec_$v; rm -rf $R $W/out_$v $W/memo_$v; mkdir -p $R
  $FC record $X/sci_fub_er_base.metta $R > /dev/null
  python3 $H/fe_base.py $X/sci_fub_er_base.metta $R --img $IMG --routed 1 --fe-check $FC \
    --capture ${BASECAP_DIR:?BASECAP_DIR}/existential_residual.capture.out > /dev/null
  echo "$v check: $($FC check $R $X/sci_fub_er_b200.metta)"
  FE_CHECK=$FC CETTAPACK_FAST_EDIT=1 FE_REC=$R FE_MEMO=$W/memo_$v sh $ROOT/bench/sc1/accept/route1a.sh $W/out_$v sci_fub_er_b200
  grep "^ROUTE" $W/out_$v/log.txt | sed "s/^/$v ledger: /"
done
G=$X/fe_sci_fub_er_b200.gate.json; i=0; while [ ! -s $G ] && [ $i -lt 120 ]; do sleep 5; i=$((i+1)); done
echo "old gate: $(cat $G 2>/dev/null | tail -1)"; grep "^FE-GATE" $W/out_old/log.txt | sed "s/^/old ledger: /"
(cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 1200 ./cetta --lang petta --profile extended --space-engine native $X/sci_fub_er_b200.metta > $W/plain.out 2> /dev/null); echo "plain rc=$?"
cmp -s $W/plain.out $W/out_new/o/sci_fub_er_b200.route.out && echo "new route answer == plain chainer: yes" || echo "new route answer == plain chainer: NO"
