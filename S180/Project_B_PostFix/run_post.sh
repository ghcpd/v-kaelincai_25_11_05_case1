#!/usr/bin/env bash
bash setup.sh
bash run_tests.sh
cp logs/log_post_fix.txt ../results/log_post_fix.txt || true
cp performance/time_post_fix.txt ../results/ || true
