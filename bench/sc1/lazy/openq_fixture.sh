#!/bin/sh
# p2a (iii) (p1a review 3 finding 4): open-query router rule. The smokes KB + one open query with several answers
# (the sp_fixture.sh file, whose hnone arm returned 2 of 4 answers natively). The routed file must emit pln-qo
# (no native try), and its stdout must equal the chainer-only (plain) run's byte for byte (gate (f)).
# usage: openq_fixture.sh OUTDIR
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
O=${1:?outdir}; mkdir -p $O; IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; n=p2a_openq_smokes
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
{ sed -n '1,/^!(test (query/p' $X/smokes.metta | sed '$d'
  echo '!(query 500 smokesKb (: $prf (Inheritance $x (IntSet smokes)) $tv))'
  } > $X/$n.metta
r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $O/cache --exporter $ROOT/bench/s1/kernel/export_kb3.py --kernel $IMG/cetta --chainer $IMG --tvlib $IMG/tv_formulas.metta)
set -- $r; DAG=$3; MAP=$4
python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $O/p2o.out 2> $O/p2o.err
python3 $H/gen_lazy.py $X/$n.metta $DAG $MAP $O/p2o.out $X/${n}_r > $O/gen.log 2>&1; grep "open queries" $O/gen.log
nqo=$(grep -c '^!(pln-qo ' $X/${n}_r.route.metta); nqi=$(grep -c '^!(pln-qi ' $X/${n}_r.route.metta); echo "route: pln-qo=$nqo pln-qi=$nqi"
run() { (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native $1 > $O/$2.out 2> $O/$2.err); echo "$2 rc=$?"; }
run $X/$n.metta plain; run $X/${n}_r.route.metta route
# the routed file defers the static compileadds, so their printed lines are absent (the replay/whole-file gate
# restores them); here the query's answer lines must equal the plain run's last lines, in order
grep '^(: ' $O/route.out > $O/ra.txt; k=$(wc -l < $O/ra.txt); tail -n $k $O/plain.out > $O/pa.txt
ok=FAIL; cmp -s $O/pa.txt $O/ra.txt && [ $k -ge 2 ] && [ "$nqo" = 1 ] && [ "$nqi" = 0 ] && ok=PASS
echo "open-query answers: route=$k, equal to plain's last $k lines: $(cmp -s $O/pa.txt $O/ra.txt && echo yes || echo no)  OPENQ_FIXTURE=$ok"
# control (SP_RESULTS hnone): give each root of the kernel answer its own correct proof (as sp_fixture.sh's hand
# arms), so every guard passes. With the rule off the native stream is incomplete; with it on the chainer answers.
python3 - $DAG $MAP > $O/p2o_hand.out <<'PY'
import sys
q=[l.split() for l in open(sys.argv[1]) if l.startswith('Q ')][0]; roots=q[3:3+int(q[2])]
lab={l.split(' ',1)[0]:l.rstrip('\n').split(' ',1)[1] for l in open(sys.argv[2]) if not l.startswith('Q ')}
for r in roots:
    nm,st=lab[r].split(' = ',1); print('Q',q[1],st,nm)
PY
for m in chainer native; do
  GEN_LAZY_OPEN=$m python3 $H/gen_lazy.py $X/$n.metta $DAG $MAP $O/p2o_hand.out $X/${n}_h$m > $O/h$m.gen.log 2>&1
  run $X/${n}_h$m.route.metta h$m; grep '^(: ' $O/h$m.out > $O/h$m.txt
  echo "hand proofs, rule $( [ $m = chainer ] && echo on || echo off): answers=$(wc -l < $O/h$m.txt) chainer=$k equal=$(cmp -s $O/pa.txt $O/h$m.txt && echo yes || echo no)"
done
v=FAIL; [ $ok = PASS ] && cmp -s $O/pa.txt $O/hchainer.txt && ! cmp -s $O/pa.txt $O/hnative.txt && v=PASS
echo "OPENQ_FIXTURE_ALL=$v (rule on: open query == chainer, with production and hand proofs; rule off + hand proofs: incomplete native stream reproduced)"
