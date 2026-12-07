#!/bin/sh
# p3a: an empty pack does not certify scope "any" (P2H review nit 2). usage: p3a_empty_pack.sh OUTDIR IMG TCC TCC_P2H TCERT [PROGRAM]
# PROGRAM (default brag: base_rate_acceptance_game_pettachainer, whose export is empty) is looked up in a fresh cache with
# --use open and --use closed, by this branch's t_cc and by P2H's t_cc (before), and its certificate is replayed in both
# contexts.
set -u
OUT=$1; IMG=$2; TCC=$3; TCP=$4; TCERT=$5; N=${6:-base_rate_acceptance_game_pettachainer}
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd); REG=$ROOT/bench/sc1/contracts/registry.txt; TV=$IMG/tv_formulas.metta
rm -rf $OUT; mkdir -p $OUT; cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $OUT/deny.txt
K="--kernel $IMG/cetta --chainer $IMG --tvlib $TV --deny $OUT/deny.txt --decl $REG --require ordered-stream"
for t in p3a p2h; do T=$TCC; [ $t = p2h ] && T=$TCP
  for u in closed open; do r=$($T cc $IMG/examples/$N.metta $OUT/c_$t $K --use $u); echo "LOOKUP t_cc=$t use=$u: $(echo $r | cut -d' ' -f1) $(echo $r | sed -n 's/.* p2h=\([^ ]*\).*/p2h=\1/p')"; done
  e=$(ls -d $OUT/c_$t/*-*/ | head -1); echo "DECL t_cc=$t scope=$(sed -n 's/.*"scope": "\([^"]*\)", "scope_by": "\([^"]*\)".*/\1 scope_by=\2/p' $e/decl.json) rules=$(grep -o '"rules": \[[^]]*\]' $e/decl.json) folds=$(grep -o '"folds": \[[^]]*\]' $e/decl.json) dag_nodes=$(awk 'NF && $1!="N" && $1!="Q"' $e/kb.dag | wc -l)"; done
e=$(ls -d $OUT/c_p3a/*-*/ | head -1)
python3 $H/p3a_emit.py --tcert $TCERT --registry $REG --tvlib $TV --entry $e --program $IMG/examples/$N.metta --out $OUT/empty.cert.json
python3 -c "import json; p=json.load(open('$OUT/empty.cert.json'))['pack']; print('CERT pack scope=%s rules=%d folds=%d' % (p['scope'], len(p['rules']), len(p['folds'])))"
for u in closed open; do echo "REPLAY use=$u: $(python3 $H/p3a_replay.py $OUT/empty.cert.json --entry $e --registry $REG --tvlib $TV --use $u)"; done
