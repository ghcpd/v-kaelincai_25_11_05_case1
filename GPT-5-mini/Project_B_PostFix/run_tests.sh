#!/usr/bin/env bash
# Run Project B (Post-Fix) tests: start server, run tests, stop server, collect logs
set -e

# Activate venv if present
if [ -f ".venv/Scripts/activate" ]; then
  . .venv/Scripts/activate
fi

# Ensure script runs from project root
cd "$(dirname "$0")"

# Run tests
python tests/test_post_fix.py

# Collect logs and performance data
mkdir -p logs
cp logs/test_post_fix.log logs/
cp src/logs/app_post_fix.log logs/ || true

echo "Post-Fix tests completed. Results in results/results_post.json"