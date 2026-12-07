#!/bin/sh
# p4a_contract_test.sh (P4A order item 1, the P2H contract-test pattern): t_cc load checks of the full-closure contracts.
# usage: p4a_contract_test.sh OUTDIR     env: IMG (with examples/s0_w2_wmtm.decl and the p4a_w2_* variants), TCC
set -u
H=$(cd $(dirname $0) && pwd); ROOT=$(cd $H/../../.. && pwd); O=$1; rm -rf $O; mkdir -p $O; X=$IMG/examples; REG=$ROOT/bench/sc1/contracts/registry.txt
cat $ROOT/bench/s2/inproc/search_dep.txt $ROOT/bench/s2/inproc/search_dep_s2.txt > $O/deny.txt
K="--kernel $IMG/cetta --chainer $IMG --tvlib $IMG/tv_formulas.metta --deny $O/deny.txt --decl $REG"
for v in s0_w2_wmtm p4a_w2_exact p4a_w2_badeps p4a_w2_epsexact p4a_w2_nodecl; do
  printf '%s\t%s\n' $v "$(cat $X/$v.decl 2>/dev/null | grep -v '^#' | tr '\n' ';')" >> $O/overrides.tsv
  for req in observation:full-closure-interval observation:full-closure-tv ordered-stream; do
    set -- $($TCC cc $X/$v.metta $O/cc $K --require $req --use closed); printf 'CONTRACT_LOAD %s require=%s status=%s %s\n' $v $req $1 "$6"; done
  k=$($TCC cc $X/$v.metta $O/cc $K | awk '{print $2}'); ov=$X/$v.decl; [ -f $ov ] || ov=
  printf 'P2H_VERIFY_PY %s %s\n' $v "$(python3 $ROOT/bench/sc1/contracts/p2h_decl.py verify $O/cc/$k $REG $ov | cut -d' ' -f1-4)"
  printf 'DECL %s p4a=%s manifest_p4a_eps=%s\n' $v "$(grep -o '"p4a": {[^}]*}' $O/cc/$k/decl.json || echo -)" "$(grep -o '"p4a_eps": "[^"]*"' $O/cc/$k/manifest.json || echo -)"
done
echo CONTRACT_TEST_DONE
