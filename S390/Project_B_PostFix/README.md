# Project B - Post-Fix (Hardened)

This project contains a Flask app (`src/fixed_app.py`) that checks `Content-Length`, handles `RequestEntityTooLarge` and returns HTTP 413 JSON responses.

How to run (Linux/WSL):

./setup.sh
./run_tests.sh

Test results will be saved to `shared/results/results_post.json` and logs in `logs/log_post_fix.txt`.
