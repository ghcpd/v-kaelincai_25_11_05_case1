# Crash/Exception Detection and Mitigation Experiment

This workspace includes two projects:
- `Project_A_PreFix`: vulnerable Flask upload server that crashes upon oversized uploads
- `Project_B_PostFix`: hardened Flask server that gracefully handles oversized uploads

Overview:
- The test harness simulates file uploads (small, boundary, oversized, malformed, concurrency) and verifies behavior.
- Project A intentionally crashes by invoking `os._exit(1)` when the app detects a `RequestEntityTooLarge` error.
- Project B prevents crashes and returns `HTTP 413` with a JSON error.

Acceptance criteria:
- Pre-fix: oversize upload results in process crash (crash_count>0), other uploads fail while the process restarts.
- Post-fix: oversize returns `HTTP 413` and server remains operational for subsequent requests (crash_count == 0).

Run the full experiment (Linux/WSL):

./run_all.sh

Results and artifacts are found under `shared/results` and `shared/compare_report.md`.
