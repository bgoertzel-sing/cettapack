# p2f forced mismatch (order Do 3) and control, with probation + 2 warm rounds after the cold path (RUNS_AFTER=2):
#   mm_er:  existential_residual e0 (tv, covered; P2F_GUARD=none so the TV edit takes the P2F path): P2F_FORCE_MISMATCH -> the edited form keeps the previous version's cap line
#           (a covered edit whose answer change the reuse misses); the printed answer is wrong, verification must say DIFF
#   mm_sm:  smokes e9 (fact_rm, covered): no TV-patched form, so one digit of cap line 0 changes
#   nat_er: existential_residual e1 (tv, covered, the natural mismatch found in pilot2; P2F_GUARD=none): no injection
#   ctl_sm: smokes e10 (fact_rm, covered), no injection: control, the version must route and HIT only after EQ
. /home/openclaw/research-agent/projects/cettapack/scratch/p2f/env.sh
P2F_GUARD=none P2F_FORCE=1 RUNS_AFTER=2 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/mm_er existential_residual 0
P2F_FORCE=1 RUNS_AFTER=2 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/mm_sm smokes 9
P2F_GUARD=none RUNS_AFTER=2 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/nat_er existential_residual 1
RUNS_AFTER=2 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/ctl_sm smokes 10
echo MM_DONE
