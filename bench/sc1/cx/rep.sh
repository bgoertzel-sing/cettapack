cd /hive/protomega2/work/tmp/scp1/cx; export PATH=/hive/protomega2/work/toolchain/env/bin:$PATH
gcc -g -O1 -fsanitize=address -ffp-contract=off -o t_exp2_asan t_exp2.c cpx_exp.c cpx_term.c cpx_util.c -lm 2>&1 | grep -E "error" | head -5
ASAN_OPTIONS=detect_leaks=0 timeout 200 ./t_exp2_asan ../img/examples/smokes.metta ../img/examples/existential_residual.metta ../img/examples/direct.metta ../s0/s0_w3_benchgen.metta ../suite/test_explicit_exists.metta 2>&1 | grep -E "REPEAT|ERROR|#[0-4] " | head -14
echo REP_DONE
