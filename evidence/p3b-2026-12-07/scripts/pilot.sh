#!/bin/sh
. /home/openclaw/research-agent/projects/cettapack/scratch/p3b/env.sh
echo "pilot start $(date -u +%T) head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)" > $D/pilot.log
flock /tmp/cettapack-bench.lock env IMG=$D/img P3A_FORCE_BADCERT=e2e_base_rate_cache sh $D/e2e_run.sh $D/pilot1 1 direct base_rate_cache existential_residual explicit_exists > $D/pilot1.log 2>&1; echo "pilot1 rc=$? $(date -u +%T)" >> $D/pilot.log
echo PILOT_DONE >> $D/pilot.log
