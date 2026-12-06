# P2A rebase onto main 2bc37c9 (t-2026-12-06-cettapack-sc-p2a-rebase)

Supersedes: t-2026-12-05-cettapack-sc-p2a-snapshot-p9

Branch hive/t-2026-12-06-cettapack-sc-p2a-rebase = main 2bc37c9 + merge of the reviewed P2A head ff7f692
(merge commit a041da1, first parent 2bc37c9). A merge, not a rebase: the 14 reviewed P2A commits keep their hashes,
so review 2 still points at real commits, and the conflicts are resolved once, in one place.
Host: pop-os (nproc 8), 2026-12-06.

## Conflicts (3 files) and resolution

| file | main side | P2A side | resolution |
|---|---|---|---|
| bench/s1/kernel/export_kb3.py, header | interval contract (IV, OPA/OPB/OPM; PR 19) and sc-fe snap() + FE_SNAP (PR 20) | KB/K with gen, scbr; snap(kb,new) for every query form; BUD budget literals | IV line kept; P2A's KB/K/snap kept; sc-fe snap()/FE_SNAP dropped, as bench/sc-fe/REPORT.md item 8 asks |
| bench/s1/kernel/export_kb3.py, query arms | collapse/test: snap() only if FE_SNAP | collapse/test: snap(kb,False), BUD.append | P2A's arms. Same snapshot behaviour as FE_SNAP=1, plus BUD |
| bench/s1/kernel/pln_kernel3.c, parser | M or N (interval MP) line | new U (inversion with node rates) line, M line | both: U line, then main's M or N line |
| bench/s2/inproc/proof_proto2.py, empty roots | EMPTY message, continue (sc-fe r2 fix 81304ac) | NOANS message, continue | same behaviour on both sides; P2A's NOANS line kept, comment covers both causes (no stderr consumer reads either message) |

Follow-on, no behaviour change: bench/sc-fe/fe_rebuild.py no longer sets CETTAPACK_FE_SNAP (the flag has no reader any more).
The joint tier (kernel/) is untouched: git diff 2bc37c9 HEAD -- kernel is empty.
Default exports (no interval contract) are unchanged relative to ff7f692: the only exporter diff vs ff7f692 is main's IV line
and the OPA/OPB/OPM letters, which are A/B/M unless the pack carries (cettapack-contract interval-andor).

## Checks

1. Suite TV-exact (suite/). run_kern.sh over the 57 files of coverage/files_q.txt (image: PeTTaChainer b0e24f9b test tree on pop-os),
   once with the ff7f692 exporter+kernel and once with the merged ones. All 283 output files (dag, map, k3, stderr) byte-identical
   (kernel_byte_compare.txt). cov_cmp.py against this host's chainer references:
   - cmp_m_localref.tsv: EXACT 76/216. Here forward_incremental_base_rates finished in the chainer, so its 4 queries are exact directly.
   - cmp_m_committedref.tsv: the same references with forward_incremental_base_rates removed (as in the committed run, where it
     timed out): EXACT 72/216, and its rows sorted are identical to coverage/cmp_p9_review1.tsv (all 216 rows, every column);
     the 4 forward_incremental rows of cmp_m_localref.tsv equal cmp_p9_review1_fibr.tsv. So 72 + 4 = 76, per-id status identical.
   - cmp_ff_localref.tsv (ff7f692) equals cmp_m_localref.tsv byte for byte.
   (suite.sh lists the 3 py fixtures twice; cov_cmp was run on stems.txt, which has each file once.)
2. p9_fallback.txt: p9_fallback.py on the merged exporter + kernel: 8/8, output identical to review1/p9_fallback_8of8.txt.
3. 1a acceptance RUNS=3 (acc/): accept.sh + summ + fb_gate + run_tveq + proof_check, chain as review1/acc4 (acc_chain.sh).
   cetta = sc1 build on pop-os (CeTTa 9c25ad10 + 0005/0009/0010/0013/0014; upstream/ is identical between ff7f692 and this branch),
   sha256 1e35160570b7776a. Image from bench/sc1/make_image.sh.
   13/13 workloads, 39/39 GATE lines replay_vs_plain=PASS, warm sum of medians 2.98x (chainer 117343 ms, router 39365 ms),
   router floor 1.00x (no workload below 1.00), same 8 routed as acc4, fb 11 FB_GATE_PASS + 2 FB_NA (same as acc4),
   TVEQ lines identical to acc4 (14/14), proof check identical to acc4.
   One label differs from acc4: base_rate_acceptance_game_pettachainer reads "no (cost)" instead of "no (no native answer)";
   summ.py checks cost before the native answer, and here its replay arm was slower than plain (7289 vs 6967 ms). Routed: no, both times.
4. Fast edit check (fe/). fe_edits.py over all 294 edit scripts, BASECAP_DIR = this run's 1a captures:
   verdicts.tsv equals bench/sc-fe/out/verdicts_r2.tsv in workload, id, class, op, verdict, reason, base, new and kbs for all 294 rows
   (93 covered, 171 not covered, 30 none); only check_ms differs. For s1_w4 there is no 1a capture on this host; its plain chainer
   stdout (s1-popos run r1, program sha 45a0711a, no merge/revision) stands in for the merge flag.
   fe_adv.py with the gate: 14/14 expected verdicts, the 3 covered cases rebuild (fe_rebuild now without FE_SNAP, through P2A's
   snapshots) and agree under fe_verify; every field compared equals out/adv_r2.jsonl.
5. Joint tier (tests/): kernel/joint 41 tests OK, kernel/joint_bounds 9 tests OK. Interval tests (bench/iv/test_interval_ops.py): 13 OK, 1 skipped.

6. w4 export (w4_export.txt): export_kb3.py of ff7f692 and of this branch on s1_w4.metta (sha 45a0711a), PYTHONHASHSEED=0:
   dag, map and stderr byte-identical; dag sha256 153d3c4e22cdd675 = the committed s1_w4.py.dag in
   evidence/p2a-2026-12-05/i_cexport/py_outputs.sha256. So the w4 whole-file gate of P2A (ii) carries over, as in review1/exporter_same.txt.
   The w4 chainer gate itself (about 30 min per run) was not re-run.
