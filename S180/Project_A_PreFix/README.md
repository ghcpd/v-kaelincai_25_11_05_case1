Project A - Pre-Fix

Run:
 bash setup.sh
 bash run_pre.sh

This project starts a vulnerable Flask app on port 5001. If a request with content-length >100MB is sent, the app will simulate a crash by exiting the process.
