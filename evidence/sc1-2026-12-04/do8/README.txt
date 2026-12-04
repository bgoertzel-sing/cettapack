cols: name exporter PYTHONHASHSEED rc ms dag_sha16 map_sha16
old=7e6f5ab export_kb3.py, new=OSet fix. Image: bench/sc1/make_image.sh (PeTTaChainer b0e24f9b, PeTTa e038e4db).
13 workloads (w1 + w2 + w3): old==new, seed-invariant.
Suite cases test_explicit_exists, test_forward_backward_compose: old dag/map flip with seed (0,2 vs 1,random); new identical for all seeds.
