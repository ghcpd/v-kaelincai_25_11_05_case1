#!/usr/bin/env bash
set -e
ROOT=$(cd "$(dirname "$0")"/.. && pwd)
cd "$ROOT/Project_A_PreFix"
# Start server in background
python src/buggy_upload.py &
SERVER_PID=$!
sleep 1
# Run tests
python tests/test_pre_fix.py
# Server should be stopped by tests if necessary; ensure it's killed
kill -9 $SERVER_PID 2>/dev/null || true
# Collect logs
cp src/../logs/pre_fix.log logs/ || true
mkdir -p ../../results
cp tests/results_pre.json ../../results/ || true
