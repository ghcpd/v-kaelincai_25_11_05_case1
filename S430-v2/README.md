# Crash/Exception Detection and Mitigation - Flask Upload Example

This repository contains two projects:

- Project_A_PreFix: A vulnerable Flask upload app that simulates a worker crash when receiving uploads larger than 100MB.
- Project_B_PostFix: A hardened Flask upload app that catches oversized uploads and returns HTTP 413 error without crashing.

Use `run_all.sh` to run both experiments and generate compare_report.md. See the individual `run_tests.sh` scripts under each project folder to run only one project.

Acceptance criteria:
- Crashes are observed in the pre-fix run where oversized payloads are sent (crash_count > 0)
- Post-fix returns HTTP 413 with JSON body and no worker crashes
- Concurrent uploads continue to be served when post-fix handles the error

To run:
- Unix-like: ./run_all.sh (requires bash)
- Windows: run_all.ps1 or use PowerShell to run `run_pre.ps1` and `run_post.ps1`

Limitations:
- Application-layer handling prevents process-level crashes triggered by request payloads in typical setups, but cannot prevent OS-level OOM or kernel-level problems when system resources are fully exhausted.
- The test simulates a crash by explicit process exit in the pre-fix implementation; in production, unhandled errors can cause worker failure in some WSGI servers.
- For high reliability use additional operational controls: reverse-proxy size limits, rate limiting, worker timeouts, and circuit breakers.

Note: The shell scripts are for Unix-like environments. On Windows, use the included `run_pre.ps1` and `run_post.ps1` PowerShell scripts, or run from Git Bash / WSL for the `sh` scripts.
