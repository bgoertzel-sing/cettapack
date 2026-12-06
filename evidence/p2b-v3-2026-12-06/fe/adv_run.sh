#!/bin/sh
# p2b-v3 (review 1 fix): v2's adv_run.sh, outputs into scratch/p2b-v3
W=/home/openclaw/research-agent/projects/cettapack/wt/p2b-v2; D=/home/openclaw/research-agent/projects/cettapack/scratch/p2b-v2; O=/home/openclaw/research-agent/projects/cettapack/scratch/p2b-v3
export SCX=$D/img/examples/ IMG=$D/img BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check SCINC_TMP=$O/scinc
export LD_LIBRARY_PATH=/home/openclaw/research-agent/projects/cettapack/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
mkdir -p $O/scinc; rm -rf $O/adv; rm -f $O/adv.jsonl
python3 $W/bench/sc-fe/fe_adv.py $O/adv $O/adv.jsonl > $O/fe_adv.log 2>&1; echo "fe_adv rc=$?" >> $O/fe_adv.log
