#!/bin/sh
# p4a: every certificate P3B accepted, replayed by this tree's replayer: default semantics (propagate) and --empty-proofs reject
. /home/openclaw/research-agent/projects/cettapack/scratch/p4a/env.sh
R=$W/bench/sc1/cert/p3a_replay.py; S=$P/scratch/p3b; REG=$W/bench/sc1/contracts/registry.txt; TV=$S/img_acc/tv_formulas.metta
for mode in propagate reject; do n=0; a=0
  while IFS='	' read -r cert ctx; do n=$((n+1)); v=$(python3 $R $cert $ctx --empty-proofs $mode | tail -1); case "$v" in "P3A_REPLAY ACCEPT"*) a=$((a+1));; *) echo "RECHECK_FAIL router $mode $cert $v";; esac; done < $S/router_ctx.list
  echo "RECHECK router mode=$mode accept=$a/$n"
  n=0; a=0
  for c in $S/w134/*.cert.json; do want=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['pack']['deps']['kb.dag'])" $c)
    e=$(for d in $S/w134/ccache/*/; do [ "$(sha256sum $d/kb.dag | cut -d' ' -f1)" = $want ] && echo $d && break; done)
    n=$((n+1)); v=$(python3 $R $c --entry $e --registry $REG --tvlib $TV --coverage all --empty-proofs $mode | tail -1); case "$v" in "P3A_REPLAY ACCEPT"*) a=$((a+1));; *) echo "RECHECK_FAIL w134 $mode $c $v";; esac; done
  F2=$W/bench/s2/eq/f2; n=$((n+1)); v=$(python3 $R $S/brag/brag.cert.json --dag $F2/r1u.dag --map $F2/r1u.map --registry $REG --tvlib $TV --manifest $S/brag/manifest.json --coverage all --empty-proofs $mode | tail -1)
  case "$v" in "P3A_REPLAY ACCEPT"*) a=$((a+1));; *) echo "RECHECK_FAIL brag $mode $v";; esac
  echo "RECHECK w134+brag mode=$mode accept=$a/$n"
done
sed -e 's#/wt/p3b/#/wt/p4a/#; s#/scratch/p3b/p3a_seeds_regression.tsv#/scratch/p4a/ev/p3a_seeds_regression.tsv#' $S/p3a_seeds_regression.py > $D/ev/p3a_seeds_regression.py
python3 $D/ev/p3a_seeds_regression.py
echo RECHECK_DONE
