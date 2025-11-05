#!/usr/bin/env bash
python -u src/app.py &
PID=$!
echo "Server PID=$PID"
sleep 1
pytest -q tests/test_post_fix.py || true
kill $PID || true
