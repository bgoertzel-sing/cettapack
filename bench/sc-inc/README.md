# bench/sc-inc: incremental update of the Phase 1a cache (design study)

Report: PLN_SC_INC.md (this directory; sources and fill scripts in report_src/). Nothing here changes the kernel, the exporters or the router. The only exporter
copy is the instrumented one written by mkseg_exporter.py (one extra stderr line per query); depmap.py
checks that its dag and map match the original's byte for byte on every base.

Image: IMG=/hive/protomega2/work/tmp/scp1/img2 (cetta 06693ec0 + PeTTaChainer image of 1a v3.2), examples in $IMG/examples.
Scratch: /hive/protomega2/work/tmp/scinc (SCINC_TMP). Load rule: chainer runs one at a time, and only when load1 < 8.

| script | what | output |
|---|---|---|
| edits.py gen W | seeded single-atom edit list (seed = first 8 hex of sha256(W)); 21 edits: 5 tv, 4 fact_add, 4 fact_rm, 3 rule_add, 3 rule_rm, 2 query_add | edits/W.json (committed) |
| edits.py apply W ID OUT | the edited program; every other form keeps its exact bytes | OUT |
| depmap.py W | full re-export per edit (instrumented copy), per-query segments with exact starts, relocated, sha-compared | out/depmap_W.jsonl |
| relevance.py [--naive] W.. | option (b) dag rule: predicted vs measured changed segments; stale = changed but not predicted | out/relevance*.jsonl |
| mkcap.py SRC OUT [--noq] | the 1a capture program (byte-equal to gen_lazy's on smokes and toothbrush); --noq drops the queries | |
| capdiff.py W --noq | chainer capture of the base and of each edit; cap lines compared through the edit | out/capdiff_W_noq.jsonl |
| iso.py W --shuffle/--half S | cap lines of a permuted or halved program vs in context | out/iso_W.jsonl |
| fx.py P | each form compiled alone vs in context (stale-line canary); fixtures/fx_spec.metta must mismatch | out/fx.jsonl |
| cappart.py W | partial work per edit: compile only the new/changed form; sha vs in-context line | out/cappart_W.jsonl |
| proto.py W ID BASECAP | prototype: memo-patched replay file vs 1a cold path, byte compare | out/proto.jsonl |
| memochk.py W BASECAP N [SEED] | N seeded unedited forms compiled alone vs the base's 1a in-context capture (w4 check without a 30-min edited capture) | out/memochk_W.jsonl |
| summ.py ACC_LOG W4_LOG | tables 0-2 of the report (1a cold ledger, dependency map, cost per edit) | out/tables.md |
| mkseg_exporter.py OUT | writes the instrumented export_kb3 copy (SEGSTART lines) used by depmap.py | |

Reproduce (in order; the w4 lines are heavy):
```
for w in smokes deductionrevision toothbrush machine_failure_inversion s0_w3_benchgen s1_w4; do python3 edits.py gen $w; done
for w in smokes deductionrevision toothbrush machine_failure_inversion s0_w3_benchgen s1_w4; do python3 depmap.py $w; done
python3 relevance.py smokes deductionrevision toothbrush machine_failure_inversion s0_w3_benchgen s1_w4
python3 relevance.py --naive smokes deductionrevision toothbrush machine_failure_inversion s0_w3_benchgen s1_w4
for w in toothbrush machine_failure_inversion deductionrevision smokes s0_w3_benchgen; do python3 capdiff.py $w --noq; python3 cappart.py $w; done
for w in toothbrush machine_failure_inversion deductionrevision smokes s0_w3_benchgen; do python3 iso.py $w --shuffle 1; python3 iso.py $w --half 2; done
for f in fixtures/*.metta; do python3 fx.py $f; done
for i in 5 6 7 8 0 1; do python3 proto.py s0_w3_benchgen $i $ACC/o/s0_w3_benchgen.capture.out; done   # ACC = 1a v3.2 acceptance dir
python3 cappart.py s1_w4; python3 memochk.py s1_w4 $W4/o/s1_w4.capture.out 40   # W4 = 1a w4 gate dir (capture.out of the unedited w4)
python3 summ.py $ACC/log.txt $W4/log.txt > out/tables.md
R8="base_rate_acceptance_game_pettachainer direct existential_residual flyingraven raveninduction raveninduction_implication_pettachainer s0_w2_wmtm stationops_fold_inverse"
for w in $R8; do python3 edits.py gen $w; python3 depmap.py $w; done   # dag part for the other 8 S2 files (python only)
python3 relevance.py smokes deductionrevision toothbrush machine_failure_inversion s0_w3_benchgen s1_w4 $R8   # 0 stale over 264 edits
```
