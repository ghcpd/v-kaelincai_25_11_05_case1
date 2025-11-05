#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv_pre"
LOG_FILE="$SCRIPT_DIR/logs/log_pre_fix.txt"
TIME_FILE="$SCRIPT_DIR/performance/time_pre_fix.txt"

# Setup
bash "$SCRIPT_DIR/setup.sh"

# Source venv
source "$VENV_DIR/bin/activate"

# Create upload directory
mkdir -p "$SCRIPT_DIR/uploads"

# Start Flask app in background
cd "$SCRIPT_DIR/src"
python app.py > "$LOG_FILE" 2>&1 &
APP_PID=$!
echo "Started Pre-Fix Flask app (PID: $APP_PID)"

# Give app time to start
sleep 2

# Run tests
cd "$SCRIPT_DIR"
start_time=$(date +%s.%N)
python tests/test_pre_fix.py || true
end_time=$(date +%s.%N)

# Calculate elapsed
elapsed=$(echo "$end_time - $start_time" | bc)
echo "Test execution elapsed: ${elapsed}s" >> "$TIME_FILE"

# Stop Flask app
kill $APP_PID 2>/dev/null || true
wait $APP_PID 2>/dev/null || true

echo "Pre-Fix tests completed. Check logs at $LOG_FILE"
