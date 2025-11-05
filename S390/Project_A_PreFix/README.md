# Project A - Pre-Fix (Vulnerable)

This project contains a Flask app (`src/buggy_app.py`) configured with MAX_CONTENT_LENGTH = 100MB but with an error handler that simulates a crash on RequestEntityTooLarge.

How to run (Linux/WSL):

./setup.sh
./run_tests.sh

Test harness will generate test files in `tests/`, start the server, execute test cases, and write `results_pre.json` to `shared/results/`.

Logs are stored in `logs/log_pre_fix.txt`.
