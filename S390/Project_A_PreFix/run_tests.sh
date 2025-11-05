#!/usr/bin/env bash
set -e
ROOT=$(dirname "$0")
cd "$ROOT"

# Create venv if needed
if [ ! -d venv ]; then
  ./setup.sh
fi
. venv/bin/activate

# Start server in background
python src/buggy_app.py &
PID=$!
echo "Started buggy server PID=$PID"

# Run tests
python tests/test_pre_fix.py || true

# Collect logs
mkdir -p logs
cp -v logs/log_pre_fix.txt logs/log_pre_fix.txt

# Kill server
kill $PID || true

# Summarize
echo "Logs available at logs/log_pre_fix.txt"
