#!/bin/sh
# p2c final chain (run under: flock /tmp/cettapack-bench.lock sh final_chain.sh). Rebuild cetta-sc1 with the refreshed 0014
# C exporter, then 1a acceptance RUNS=3, e2e served RUNS=3, fast-edit + adversarial, joint unittests. One timed job at a time.
set -u
P=/home/openclaw/research-agent/projects/cettapack; W=$P/wt/p2c; D=$P/scratch/p2c; B=$D/build/cetta-sc1; L=$D/final_chain.log
log(){ echo "$(date -u +%T) $*" >> $L; }
: > $L; log "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
if [ "${SKIP_BUILD:-0}" != 1 ]; then
  # 0014 refresh into the build tree: apply the branch's 0014 patch on the pre-0014 commit in a temp worktree, copy the
  # C exporter files (the other 0014 hunks are unchanged; 0013 delta commits sit on top of them)
  T=$D/ptree0014; rm -rf $T; git -C $B worktree prune; git -C $B worktree add -f $T c4e0bb33 > /dev/null 2>&1 || { log "WORKTREE_FAIL"; exit 1; }
  git -C $T apply $W/upstream/cetta-sc1/0014-*.patch || { log "APPLY_FAIL"; exit 1; }
  for f in src/cettapack_export.c src/cettapack_cpx_term.c src/cettapack_cpx_term.h src/cettapack_cpx_util.c src/cettapack_cpx_util.h; do cp $T/$f $B/$f; done
  git -C $B add src && git -C $B commit -q -m "p2c: 0014 refresh (C exporter = export_kb3.py P9/P5/P7/p2c, wt/p2c $(git -C $W rev-parse --short HEAD))" || log "nothing to commit in build tree"
  git -C $B worktree remove --force $T
  bash $D/build.sh > $D/build_final.log 2>&1 || { log "BUILD_FAIL"; exit 1; }
  cp $B/cetta $D/cetta-sc1-final; log "built cetta $(sha256sum $D/cetta-sc1-final | cut -c1-16) build-head $(git -C $B rev-parse --short HEAD)"
fi
export LD_LIBRARY_PATH=$P/scratch/deps/swipl10/root/lib/swipl/lib/x86_64-linux:${LD_LIBRARY_PATH:-}
CETTA=$D/cetta-sc1-final TAG=acc TCC=$D/t_cc_p2c sh $W/evidence/p2c-2026-12-06/acc/acc_chain.sh; log "acc_chain rc=$? $(tail -1 $D/acc_chain.log)"
IMG=$D/img_acc TCC=$D/t_cc_p2c sh $D/served_run.sh $D/e2e_final 3 > $D/e2e_final.log 2>&1; log "served_run rc=$? $(grep 'live-served' $D/e2e_final.log)"
TAG=acc sh $W/evidence/p2c-2026-12-06/fe/fe_run.sh; log "fe rc=$? $(tail -1 $D/fe_edits.log)"
TAG=acc sh $W/evidence/p2c-2026-12-06/fe/adv_run.sh; log "adv rc=$? $(tail -1 $D/fe_adv.log)"
mkdir -p $D/tests_final
(cd $W/kernel/joint && make > $D/tests_final/joint_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_unittest.log 2>&1); log "joint rc=$? $(tail -1 $D/tests_final/joint_unittest.log)"
(cd $W/kernel/joint_bounds && make > $D/tests_final/jb_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_bounds_unittest.log 2>&1); log "joint_bounds rc=$? $(tail -1 $D/tests_final/joint_bounds_unittest.log)"
log FINAL_CHAIN_DONE
