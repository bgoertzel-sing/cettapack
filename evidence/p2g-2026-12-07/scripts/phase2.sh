#!/bin/sh
# p2g phase 2 (after run_all.sh): with the final router (rebuild rule for failing programs), under the bench flock:
#   mm2: smokes control (e10) and mm_sm (e9) again, 3 warm rounds; broken-program rows again; the suite acceptance again
#   (e2e_rep2: the first suite run, e2e_rep1, overlapped with the concurrent w4 gen_lazy pair, see RESULT); then the w4 gen_lazy
#   off/on pair once more, the two arms one after the other on a quiet host (w4_geninc2/).
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
L=$D/phase2.log; cd $D
st() { echo "$(date -u +%T) $*" >> $L; }
st "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l) load=$(cut -d' ' -f1 /proc/loadavg)"
flock /tmp/cettapack-bench.lock sh -c ". $D/env.sh; rm -rf $D/mm2; RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm2/ctl_sm smokes 10; P2F_FORCE=1 RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm2/mm_sm smokes 9" > $D/mm2.log 2>&1; st "mm2 rc=$?"
flock /tmp/cettapack-bench.lock sh $D/broken_rerun.sh > $D/broken_rerun.log 2>&1; st "broken rerun rc=$? $(tail -1 $D/broken_rerun.log)"
flock /tmp/cettapack-bench.lock sh $D/served_run.sh $D/e2e_rep2 3 > $D/e2e_rep2.log 2>&1; st "suite2 rc=$? $(tail -2 $D/e2e_rep2.log | head -1)"
flock /tmp/cettapack-bench.lock sh $D/flagsoff.sh > $D/flagsoff2.log 2>&1; st "flagsoff2 rc=$? $(grep -c 'FLAGSOFF .* SAME$' $D/flagsoff2.log) SAME"
flock /tmp/cettapack-bench.lock sh $D/w4_geninc2.sh > $D/w4_geninc2.out 2>&1; st "w4 geninc2 rc=$?"
st PHASE2_DONE
