#!/usr/bin/env bash
set -e
ROOT=$(dirname "$0")
cd "$ROOT"

if [ ! -d venv ]; then
  ./setup.sh
fi
. venv/bin/activate

python src/fixed_app.py &
PID=$!

echo "Started fixed server PID=$PID"

python tests/test_post_fix.py || true

mkdir -p logs
cp -v logs/log_post_fix.txt logs/log_post_fix.txt

kill $PID || true

echo "Logs available at logs/log_post_fix.txt"
