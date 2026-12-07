# P2H overhead: 39 programs, warm lookups 40 reps per arm, cold builds / mk_replay / verify 8 reps; arms alternated; process calls timed wall-clock (perf_counter_ns)
| step (where) | without checks, median us | with checks, median us | added, median us (per program medians; min..max) | added per query, median us |
|---|---|---|---|---|
| L warm key lookup, t_cc cc --replay (answer path, every request of a routed file) | 1047 | 1061 | 27 (-34..92) | 5 |
| L inside t_cc: the load check alone (p2h_us: manifest summary + decl.json sha + coverage) | - | 12.6 | 12.6 (11.4..20.2) | 3.90 |
| B cold key build on a MISS (signature + C export [+ declaration derivation and check]) (answer path, once per version) | 1164 | 1286 | 117 (-26..251) | 36 |
| M mk_replay.py on the cold path [+ P2H_DECL: import, decl read, contract branches] (answer path, once per version) | 18776 | 21070 | 2379 (1565..2958) | 783 |
| V background verification, p2h_decl.py verify (off the answer path, before put) | - | 19123 | 19123 (17847..21643) | - |
