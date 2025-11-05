#!/usr/bin/env bash
# Start pre-fix server, run tests, stop the server
python -u src/app.py &
PID=$!
echo "Server PID=$PID"
sleep 1
pytest -q tests/test_pre_fix.py || true
kill $PID || true
