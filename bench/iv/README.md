# bench/iv: opt-in interval (Fréchet) And/Or, ChainerGame fixture

The design and results are in docs/PLN_INTERVAL_ANDOR.md. The evidence is in evidence/iv-2026-12-05/.

- `test_interval_ops.py`: unit tests for I/J/N/K (triage canary, the edges 0 and 1, a+b = 1, c = 0, a random-joint
  soundness fuzz). `CC=gcc python3 -m unittest bench/iv/test_interval_ops.py`; set `K3_BIN` to test a prebuilt kernel.
- `fetch_suite.py DEST`: zariuq/ChainerGame-benchmarks at 75f1ca9a (sha256-checked tarball). Nothing is vendored.
  `CGB_SRC` points the adapter at `<DEST>/ChainerGame-benchmarks-<commit>/src`.
- `credal_kernel.py`: the minimal adapter for unknown-dependence (pack -> export_kb3.py -> pln_kernel3).
  `run_credal.py OUT.json [seeds]` scores it with the suite's run_game next to its Oracle and Independent controls.
  `analyze_credal.py OUT.json` writes the per-answer table and the widths.
- `stated_kernel.py OUT.json [seeds]`: unidentified-stated, potential outcomes via op N (MP with a c=0 branch).
- `flagoff_identity.sh`, `flagon_points.sh`, `native_identity.sh`: flag off is byte-identical to main (exporter, CLI
  kernel, native evaluator); flag on leaves the points unchanged.
- `exact_oracle.py`: the exact true range of any node of a mixed DAG (rational LP over the enumerated joint worlds; it
  never reads the kernel's lo/hi). `random_mixed.py K3_BIN N SEED [JOBS]`: random mixed DAGs + the reviewer's demo checked
  against it, no tolerance (evidence/iv-2026-12-06/random/).
- `exact_score_credal.py RUN.json`: rescoring of a run_credal.py run against the suite's certificates in exact rationals.
`K3_BIN` = a pln_kernel3 built from this branch (`gcc -O2 -o k3 bench/s1/kernel/pln_kernel3.c -lm`).
