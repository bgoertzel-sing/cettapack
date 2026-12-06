#!/bin/sh
# S4 acceptance runs -> out/. Needs build/ (make). For the suite step set
# CGB_SRC=<ChainerGame-benchmarks 75f1ca9>/src (it regenerates
# fixtures/suite_cases.jsonl and out/suite_summary.jsonl).
set -e
cd "$(dirname "$0")"
mkdir -p out
if [ -n "$CGB_SRC" ]; then python3 -m suite.extract fixtures/suite_cases.jsonl out/suite_summary.jsonl; fi
python3 check.py fixtures/random_cases.jsonl > out/check_random.log
python3 check.py fixtures/suite_cases.jsonl > out/check_suite.log
python3 cert_adversarial.py fixtures/random_cases.jsonl fixtures/suite_cases.jsonl > out/cert_adversarial.log
python3 -m unittest discover -s tests -t . > out/unittest.log 2>&1
tail -n1 out/check_random.log out/check_suite.log out/cert_adversarial.log out/unittest.log
