End-to-end check of patch 0014 (CeTTa a9b3a811 + 0013 + 0014, built 17:47 on this host).
For each of 15 programs: A = cettapack_pln_load of the Python export (dag/map), B = cettapack_pln_export_load(source.metta) with the export done in-process. Then the same cettapack_pln_answers call for every Q entry of the map.
Result (e2e.log): 15/15 OUT_EQ, rc 0, 38 answers in total. The whole cetta process for s0_w2_wmtm takes 237 ms with the in-process export, vs 131 ms loading the pre-exported files. The Python export alone was 29.0 s before Do 2a.
Timings are from one run on a loaded host; vm2 re-measure pending.
