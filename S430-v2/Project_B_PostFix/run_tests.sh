#!/usr/bin/env bash
set -e
ROOT=$(cd "$(dirname "$0")"/.. && pwd)
cd "$ROOT/Project_B_PostFix"
python src/fixed_upload.py &
SERVER_PID=$!
sleep 1
python tests/test_post_fix.py
kill -9 $SERVER_PID 2>/dev/null || true
cp src/../logs/post_fix.log logs/ || true
mkdir -p ../../results
cp tests/results_post.json ../../results/ || true
