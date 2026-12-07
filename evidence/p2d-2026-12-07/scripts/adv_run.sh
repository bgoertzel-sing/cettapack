#!/bin/sh
# p2d (copied from P2C, paths changed): adversarial fast-edit set (as evidence/p2b-v2-2026-12-06/fe/adv_run.sh, this branch's paths)
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2d; D=$P/scratch/p2d; TAG=${TAG:-acc}; I=$D/img_$TAG
export SCX=$I/examples/ IMG=$I BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check SCINC_TMP=$D/scinc
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
mkdir -p $D/scinc; rm -rf $D/adv; rm -f $D/adv.jsonl
python3 $W/bench/sc-fe/fe_adv.py $D/adv $D/adv.jsonl > $D/fe_adv.log 2>&1; echo "fe_adv rc=$?" >> $D/fe_adv.log
