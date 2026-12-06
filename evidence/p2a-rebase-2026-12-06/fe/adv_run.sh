#!/bin/sh
W=/home/openclaw/research-agent/projects/cettapack/wt/p2a-rebase; D=/home/openclaw/research-agent/projects/cettapack/scratch/p2a-rebase
export SCX=$D/img/examples/ IMG=$D/img BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check SCINC_TMP=$D/scinc
export LD_LIBRARY_PATH=/home/openclaw/research-agent/projects/cettapack/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
mkdir -p $D/scinc; rm -rf $D/adv; rm -f $D/adv.jsonl
python3 $W/bench/sc-fe/fe_adv.py $D/adv $D/adv.jsonl > $D/fe_adv.log 2>&1; echo "fe_adv rc=$?" >> $D/fe_adv.log

