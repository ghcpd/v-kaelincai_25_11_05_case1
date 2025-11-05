#!/usr/bin/env bash
bash setup.sh
bash run_tests.sh
cp logs/log_pre_fix.txt ../results/log_pre_fix.txt || true
cp performance/time_pre_fix.txt ../results/ || true
