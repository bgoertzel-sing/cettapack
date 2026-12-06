#!/bin/sh
cd /hive/protomega2/work/deps/cgb/ChainerGame-benchmarks-75f1ca9a95b6394b7fb593642796aff4729230f9/src
for g in "explaining-away s 1 cg_ea_s_s1 explaining-away_s_s1" "lures m 1 cg_lures_m_s1 lures_m_s1"; do set -- $g
  python3 /hive/protomega2/work/integ-wt/kernel/joint/e2e/answers.py /hive/protomega2/work/tmp/integ/acc_jsg/o/$4.jsg.r3.out /hive/protomega2/work/integ-wt/kernel/joint/out/integ/e2e/$5.rec.metta.qmap /hive/protomega2/work/tmp/integ/acc_jsg/$4.answers.jsonl > /hive/protomega2/work/tmp/integ/acc_jsg/$4.routes.json
  CG_ANSWERS=/hive/protomega2/work/tmp/integ/acc_jsg/$4.answers.jsonl python3 -m probes.cli run --family $1 --size $2 --seed $3 --rounds 20 --steps-per-query 16 --backend-class cg_record:Replay --backend-path /hive/protomega2/work/integ-wt/kernel/joint/e2e > /hive/protomega2/work/tmp/integ/acc_jsg/$4.replay.out 2>&1
done
echo SCORE_DONE > /hive/protomega2/work/tmp/integ/acc_jsg/score.done
