# p2c C exporter port log (subagent, 2026-12-06)

Goal: bench/sc1/cpx/cpx_exp.c byte-identical to HEAD:bench/s1/kernel/export_kb3.py (P9, P5, P7, p2c) on the p2c corpus.

## Done
- bench/sc1/cpx/p2c_cmp.sh written (builds t_exp, caches Python refs in scratch/p2c/cpx/cmp/ref keyed by exporter+input sha).
- Baseline run (old C) output: scratch/p2c/cpx/cmp0.txt
- cpx_term.c/h: tracked allocator cpx_x* (cpx_track flag) + Buf through it; cpx_util.c containers through cpx_x*.

## In progress
- Rewriting cpx_exp.c (full port).

## Next
- compare, fix diffs; t_exp2.c ASan; t_cc build; mk_patch0014.py (extend to the 4 cettapack_cpx_* hunks); git apply --check in ptree worktree.

## 2026-12-06 14:15 (successor subagent)
- Built new bench/sc1/cpx/cpx_exp.c from partA..E drafts + rewrite of ground_fold to HEAD algorithm (fold_feeds/fold_reads/fold_splice/subseq; the drafts had an older fold_graph/FT version) + new tail (shape, hyp KBs, query loop with floor/REFUSED/CPUF relabel, cpx_export entry with tracked alloc + state_zero). Old p2a-era file saved as scratch/p2c/cpx/cpx_exp.p2a.c.
- Fixes vs drafts: node_der computes all children before the None check (Python list comp); p5_goal computes tve of sources before the >6 check; ix_build owns a pool copy; tve/kids tokenise dynamically; joins has JSTOP early exit (fold_feeds' generator abandon).
- First compare (all except w4 and test_backward_open_query_results): 95/95 BYTE_EQ (/tmp/p2c_cmp1.txt).
- test_backward_open_query_results: exponential grounding (timeAndRule makes (AtTime (And ..) t) atoms grow); C reached 7 GB RSS in 40 s, killed. Python also times out. Run it only with CT=10 + ulimit.
- Next: w4, env variants (K3_P2C=0, K3_FOLD_STRAT=0), ASan, t_cc, patch 0014.

## 14:20
- NOTE: the parent's commit a3debe1 swept the in-progress cpx_exp.c into git (it was a working-tree change at the time). Further changes are uncommitted again.
- w4 BYTE_EQ (C 37 s, py 50 s; peak RSS 460 MB). So 96/96 comparable files BYTE_EQ before the memory-guard change (re-verify in cmp_final).
- Added memory budget: cpx_term.c cpx_xlimit/cpx_xoom (tracked bytes + term store), cpx_exp.c CPX_MAX_MB (default 4096) -> CPX_MEMORY_LIMIT on err, N 0 DAG, return -1. open_query file now stops at the limit (1 GB: 1.9 s).
- mk_patch0014.py extended to refresh export.c + cpx_term.{c,h} + cpx_util.{c,h} hunks (not yet written to the patch).
- t_exp.c/t_exp2.c (copied from bench/sc1/cx) free their buffers (LSan); p2c_asan.sh written.
- t_cc_p2c built (pre memory guard) and smoked MISS/HIT on test_query_materialize; rebuild at the end.
- Running env variants (K3_P2C=0 -> cmp_env_p2c0.txt, K3_FOLD_STRAT=0 -> cmp_env_strat0.txt).
- Next: cmp_final (full corpus), asan.txt, t_cc rebuild + smoke, patch refresh + git apply --check.

## 14:25 DONE (all acceptance items)
- cpx_util.c hash fix (hi() ignored the high word of PMap keys -> long probe chains): w4 C export 37 s -> 2.9 s, still BYTE_EQ.
- UBSan zero-length NULL memcpy/qsort/memcmp guards (cpx_exp.c, cpx_term.c).
- cmp_final.txt: 96/96 comparable BYTE_EQ (97 listed; open_query_results not comparable: py timeout, C CPX_MEMORY_LIMIT).
- cmp_env_p2c0.txt (K3_P2C=0) and cmp_env_strat0.txt (K3_FOLD_STRAT=0): 95/95 comparable BYTE_EQ (w4 not run in variants). C reads the same K3_* env vars as python.
- asan.txt: t_exp ASan/UBSan/LSan clean 96/96 (+ byte-eq vs ref), t_exp2 repeat 96/96, memory-limit path clean.
- t_cc rebuilt: scratch/p2c/t_cc_p2c; smoke t_cc_smoke.txt: MISS then HIT, cache entry = python dag/map.
- 0014 refreshed by extended mk_patch0014.py (export.c, cpx_term.c/.h, cpx_util.c hunks); git apply --check OK on ptree 23b2aba8 (0013-p2c), on build/cetta-sc1 c4e0bb33, and on build HEAD after reversing the old 0014 (saved as 0014.before.patch).
- t_ans_p2c (ptree 23b2aba8 + new 0014): in-process export answers == python dag/map answers on 96/96 files (t_ans_check.txt).
- Not done by design: no commit, no cetta-sc1/img rebuild (parent).
