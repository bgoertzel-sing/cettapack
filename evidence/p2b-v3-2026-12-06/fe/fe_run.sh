#!/bin/sh
# p2b-v3 (review 1 fix): v2's fe_run.sh, outputs into scratch/p2b-v3; image, base captures and fe_check reused from scratch/p2b-v2
W=/home/openclaw/research-agent/projects/cettapack/wt/p2b-v2; D=/home/openclaw/research-agent/projects/cettapack/scratch/p2b-v2; O=/home/openclaw/research-agent/projects/cettapack/scratch/p2b-v3
export SCX=$D/img/examples/ IMG=$D/img BASECAP_DIR=$D/basecap FE_CHECK=$D/fe_check
rm -rf $O/fe; mkdir -p $O/fe
python3 $W/bench/sc-fe/fe_edits.py $D/img $O/fe $D/fe_check > $O/fe_edits.log 2>&1; echo "fe_edits rc=$?" >> $O/fe_edits.log
