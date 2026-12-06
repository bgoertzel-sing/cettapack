"""Exact oracles for the joint-subgraph tier (S0).

These modules never import kernel/joint/jsg.py or the C library, and share no
code with the evaluator: they read the same model JSON (see jsg.py docstring)
and compute answers by different algorithms:
  enum_float   flat sum over all worlds of the unobserved variables, in floats
  enum_exact   depth-first sum over worlds in exact integers/rationals, with
               shared Beta owners integrated as polynomials (E[N]/E[Z])
  cutset_exact cutset conditioning in exact rationals, identical conditionally
               independent components grouped and raised to a power (the
               oracle for repeated-unit families; any model with a small cutset)
Factor table entries: numbers or "p/q" strings; in owner models also "t<k>"
(the rate of owner k) or "1-t<k>".  model["owners"] = [[alpha, beta], ...]
gives each owner's Beta law (integers).
"""
