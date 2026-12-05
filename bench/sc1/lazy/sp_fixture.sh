#!/bin/sh
# v3.2 (review 2 finding 2): Do 4 partial-stream rule through the production pln-qi (gen_lazy route file).
# Smokes KB + an open query with several answers. Arms: deny nothing (all native), deny the 1st native
# answer's statement (guard fails at 1 -> full fallback), deny the 2nd (fails at 2 -> partial rule),
# deny the last. Every arm's answer line must equal the chainer-only (plain) run's; the marker lines show
# which path ran. usage: sp_fixture.sh OUTDIR
set -u
H=$(cd $(dirname $0) && pwd); SC1=$(cd $H/.. && pwd); ROOT=$(cd $SC1/../.. && pwd)
O=${1:?outdir}; mkdir -p $O; IMG=${IMG:-/hive/protomega2/work/tmp/scp1/img2}; X=$IMG/examples; n=v32sp_smokes
export LD_LIBRARY_PATH=/hive/protomega2/work/toolchain/env/lib:${LD_LIBRARY_PATH:-}
{ sed -n '1,/^!(test (query/p' $X/smokes.metta | sed '$d'
  echo '!(query 500 smokesKb (: $prf (Inheritance $x (IntSet smokes)) $tv))'
  echo '!(match &self (pln-partial $k $s $K $N) (partial $K $N))'
  echo '!(match &self (pln-stream-refused $k $s $K $N) (refused $K $N))'
  echo '!(match &self (pln-fell-back $k $s) fellback)'; } > $X/$n.metta
r=$(python3 $SC1/sigcache.py $X/$n.metta --cache $O/cache --exporter $ROOT/bench/s1/kernel/export_kb3.py --kernel $IMG/cetta --chainer $IMG --tvlib $IMG/tv_formulas.metta)
set -- $r; DAG=$3; MAP=$4; echo "sig $1 $DAG"
python3 $ROOT/bench/s2/inproc/proof_proto2.py $DAG $MAP > $O/p2o.out 2> $O/p2o.err
echo "kernel answers: $(grep -c '^Q ' $O/p2o.out)"; cut -c1-160 $O/p2o.out
run() { (cd $IMG && CETTA_PETTA_SEARCH_MACHINE=1 timeout 600 ./cetta --lang petta --profile extended --space-engine native $1 > $O/$2.out 2> $O/$2.err); echo "$2 rc=$?"; }
run $X/$n.metta plain
ST=$(grep '^Q ' $O/p2o.out | while read q i rest; do python3 -c "
import sys; sys.path.insert(0,'$H'); s=sys.argv[1]; d=0
for k,c in enumerate(s):
    d+= c=='('; d-= c==')'
    if d==0: print(s[:k+1]); break" "$rest"; done)
echo "$ST" > $O/stmts.txt
arm() { tag=$1; shift; printf '%s\n' "$@" > $O/deny_$tag.txt
  GEN_LAZY_OPEN=native GEN_LAZY_DENY=$O/deny_$tag.txt python3 $H/gen_lazy.py $X/$n.metta $DAG $MAP $O/p2o.out $X/${n}_$tag > $O/$tag.gen.log 2>&1
  run $X/${n}_$tag.route.metta $tag; }
arm none ""
i=0; while read s; do i=$((i+1)); arm d$i "$s"; done < $O/stmts.txt
# hand arms: the production proof printer (proof_proto2.py) renders a 2-root query as one total-implication
# proof, so the production arms above test the guard on a malformed native stream. These arms give each root
# its own correct proof (the fact name from the map; both roots are facts here) to test an accepted prefix.
python3 - $DAG $MAP > $O/p2o_hand.out <<'PY'
import sys
q=[l.split() for l in open(sys.argv[1]) if l.startswith('Q ')][0]; roots=q[3:3+int(q[2])]
lab={l.split(' ',1)[0]:l.rstrip('\n').split(' ',1)[1] for l in open(sys.argv[2]) if not l.startswith('Q ')}
for r in roots:
    nm,st=lab[r].split(' = ',1); print('Q',q[1],st,nm)
PY
cat $O/p2o_hand.out
harm() { tag=$1; shift; printf '%s\n' "$@" > $O/deny_$tag.txt
  GEN_LAZY_OPEN=native GEN_LAZY_DENY=$O/deny_$tag.txt python3 $H/gen_lazy.py $X/$n.metta $DAG $MAP $O/p2o_hand.out $X/${n}_$tag > $O/$tag.gen.log 2>&1
  run $X/${n}_$tag.route.metta $tag; }
harm hnone ""
i=0; cut -d' ' -f3- $O/p2o_hand.out | while read s; do i=$((i+1)); st=$(echo "$s" | python3 -c "
import sys; s=sys.stdin.read(); d=0
for k,c in enumerate(s):
    d+= c=='('; d-= c==')'
    if d==0: print(s[:k+1]); break"); harm hd$i "$st"; done
# old arm: the v3.1 pln-qi / gen_lazy (git 39b462a) on the production proof stream, for comparison
OT=$O/old/bench; mkdir -p $OT/sc1/lazy; ln -sfn $ROOT/bench/s2 $OT/s2
for f in gen_lazy.py pln_lazy.metta; do git -C $ROOT show 39b462a:bench/sc1/lazy/$f > $OT/sc1/lazy/$f; done
python3 $OT/sc1/lazy/gen_lazy.py $X/$n.metta $DAG $MAP $O/p2o.out $X/${n}_old > $O/old.gen.log 2>&1
run $X/${n}_old.route.metta old
for f in $O/*.out; do t=$(basename $f .out); case $t in p2o*) continue;; esac
  echo "== $t $(grep -v '^(partial\|^(refused\|^fellback\|^\[\]\|^(rules\|^(: (smokesKb' $f | md5sum | cut -c1-8) markers: $(grep -o '(partial [0-9]* [0-9]*)\|(refused [0-9]* [0-9]*)\|fellback' $f | sort | uniq -c | tr '\n' ' ')"; done
echo SP_DONE
