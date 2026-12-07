# p2g forced mismatch and control (P2F's mm.sh cases), now RUNS_AFTER=3 (probation + 3 warm rounds), P2G router defaults:
#   mm_er:  existential_residual e0 (tv; P2F_GUARD=none so it takes the P2F path) + P2F_FORCE_MISMATCH (stale line): must be DIFF, dropped
#   mm_sm:  smokes e9 (fact_rm) + P2F_FORCE_MISMATCH (digit in cap 0)
#   nat_er: existential_residual e1 (tv, natural mismatch; P2F_GUARD=none): DIFF, dropped
#   ctl_sm: smokes e10 (fact_rm), control
# order item 1: smokes (ctl_sm) and mm_sm must stay routed with sigst=HIT in every round.
. /home/openclaw/research-agent/projects/cettapack/scratch/p2g/env.sh
P2F_GUARD=none P2F_FORCE=1 RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/mm_er existential_residual 0
P2F_FORCE=1 RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/mm_sm smokes 9
P2F_GUARD=none RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/nat_er existential_residual 1
RUNS_AFTER=3 ARMS=p2f IMG=$D/img_ed sh $A/p2f_edits.sh $D/mm/ctl_sm smokes 10
echo MM_DONE
