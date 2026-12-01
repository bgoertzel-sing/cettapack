# S1 firing-count trace (docs/PLN_KERNEL_S1.md section 1)

The patches 0001-0005 apply on top of PeTTaChainer b0e24f9b9d7106ccabf51917f1703abf3ab8c570.
They only add print lines and do not change any reduction:
- 0001 v1: `trace!` around cpu-call. REJECTED: it changed behaviour (9/11 w1 runs exit=1). Kept so the history is complete.
- 0002 v2 (53c15e5a): cpu-call `let`+`println! (cpu-fire FUN)`. Gives the formula firing counts.
- 0003 v3 (17616f11): also prints the args.
- 0004 v4 (794a89d4): `(fold-fire KIND TV|no-evidence)` at finish-aggregate. Gives the fold counts.
- 0005 v5 (2fdcf9fe): `(cpu-out FUN RESULT)` after each formula. Its output feeds kernel/pln_fire_check.c (fires_v5.txt).

Reproduce (needs the S0 toolchain: CeTTa cetta-base, SWI-Prolog 10.0.2, and the S0 env vars that run_workloads.sh documents):

    CHAINER_SRC=/path/to/PeTTaChainer OUT=/tmp/s1trace sh bench/s1/trace/run_trace.sh

The script makes branch s1-trace in CHAINER_SRC, applies all five patches with `git am`, runs w1-w3 once (RUNS=1) through the unchanged bench/s0/run_workloads.sh, and then runs tally_fires.py and fold_tally.py over $OUT.
Gate: drop every `(cpu-fire|cpu-out|fold-fire ...)` line, and the remaining stdout must be byte-identical to the untraced reference. This held on w1 (11/11), w2 (bbda4ea3) and w3 (3afdbd24).
With no arguments, the tally scripts read the original S1 run dirs (out/s1tr2..5) that the committed evidence was built from.
