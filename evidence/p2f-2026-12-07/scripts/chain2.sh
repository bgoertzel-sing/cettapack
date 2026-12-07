# p2f chain 2 (run as: flock /tmp/cettapack-bench.lock sh chain2.sh): one timed job at a time.
#  1. sets2: default guard (P2F_GUARD=deletes) on the covered TV / query_add edits of sets1 (p2f arm; the p2e arm is sets1's,
#     linked), base state copied from sets1 (same lineage)
#  2. mm.sh: forced mismatch + natural mismatch + control, with probation and 2 warm rounds
#  3. acceptance: served_run.sh (suite, RUNS=3, P2F router), acc_chain.sh (1a RUNS=3), genid_run.sh, joint tests
#  4. w4.sh
set -u
. /home/openclaw/research-agent/projects/cettapack/scratch/p2f/env.sh
L=$D/chain2.log; log(){ echo "$(date -u +%T) $*" >> $L; }
: > $L; log "start head=$(git -C $W rev-parse --short HEAD) dirty=$(git -C $W status --porcelain | grep -v '^??' | wc -l)"
for spec in "existential_residual 0 1 2 3 4" "machine_failure_inversion 0 1 2 3 4 19 20" "raveninduction 19 20" "smokes 19 20" "toothbrush 0 1 2 3 4 19 20" "s0_w3_benchgen 0 1 2 3 4 19 20"; do
  set -- $spec; w=$1; shift; mkdir -p $D/sets2/$w; [ -d $D/sets2/$w/base ] || cp -a $D/sets1/$w/base $D/sets2/$w/base
  IMG=$D/img_ed ARMS=p2f sh $A/p2f_edits.sh $D/sets2/$w $w "$@" > /dev/null 2>&1; log "sets2 $w rc=$?"
  for i in "$@"; do [ -e $D/sets2/$w/e$i.p2e ] || ln -s $D/sets1/$w/e$i.p2e $D/sets2/$w/e$i.p2e; done
done
sh $D/mm.sh > $D/mm.log 2>&1; log "mm rc=$? $(tail -1 $D/mm.log)"
sh $D/served_run.sh $D/e2e_rep1 3 > $D/e2e_rep1.log 2>&1; log "rep1 rc=$? $(grep 'live-served' $D/e2e_rep1.log | head -1)"
CETTA=$P/scratch/p2d/cetta-p2c-final TAG=acc sh $D/acc_chain.sh; log "acc_chain rc=$? $(tail -1 $D/acc_chain.log)"
sh $D/genid_run.sh > $D/genid_run.log 2>&1; log "genid rc=$? $(tail -2 $D/genid_run.log | head -1)"
mkdir -p $D/tests_final
(cd $W/kernel/joint_bounds && make > $D/tests_final/jb_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_bounds_unittest.log 2>&1); log "joint_bounds rc=$? $(tail -1 $D/tests_final/joint_bounds_unittest.log)"
(cd $W/kernel/joint && make > $D/tests_final/joint_make.log 2>&1 && python3 -m unittest > $D/tests_final/joint_unittest.log 2>&1); log "joint rc=$? $(tail -1 $D/tests_final/joint_unittest.log)"
sh $D/flagsoff.sh > $D/flagsoff.log 2>&1; log "flagsoff rc=$? $(grep -c ' SAME' $D/flagsoff.log) same"
sh $D/w4.sh > $D/w4.log 2>&1; log "w4 rc=$? $(tail -1 $D/w4.log)"
# tables (untimed): sets1 = guard off (raw fe_check trust), sets2 = default guard on the covered TV/query_add edits, w4
T=$D/tables; mkdir -p $T; V=$W/bench/sc-fe/out/verdicts_r2.tsv; TB=$A/p2f_edit_table.py
P2F_TSV=$T/sets1.tsv python3 $TB $V $(ls -d $D/sets1/*/) > $T/sets1.md 2>&1
P2F_TSV=$T/sets2.tsv python3 $TB $V $(ls -d $D/sets2/*/) > $T/sets2.md 2>&1
P2F_TSV=$T/w4.tsv python3 $TB $V $D/w4 > $T/w4.md 2>&1; P2F_TSV=$T/w4_raw.tsv python3 $TB $V $D/w4_raw > $T/w4_raw.md 2>&1
python3 $A/p2f_mm_summ.py $D/mm > $T/mm.md 2>&1
log "tables rc=$?"
log CHAIN2_DONE
