# Evaluation of GPT-5-Codex, GPT-5, Claude Sonnet 4.5, S100, and S40 on Crash/Exception Detection and Mitigation

This repository contains two projects demonstrating a crash/exception scenario in a Flask file-upload service and a hardened fix that prevents process crashes while returning graceful error responses.

Folder structure

- Project_A_PreFix/: Vulnerable implementation (Flask app) that can crash on oversized uploads
- Project_B_PostFix/: Hardened implementation that catches oversized uploads and prevents crashes
- test_data.json: Canonical test cases used by both projects
- run_all.sh: Master script that runs both projects' tests and aggregates results
- results/: Aggregated test results

Quick start (Linux/macOS or Git Bash on Windows)

1. Ensure Python 3.10+ is installed.
2. From repository root, run the full experiment:

```bash
bash run_all.sh
```

This will:
- Set up virtual environments for each project (via setup.sh)
- Start the vulnerable server, run the Pre-Fix tests, collect results
- Start the hardened server, run the Post-Fix tests, collect results
- Aggregate metrics to `results/aggregated_metrics.json` and create `compare_report.md`

Notes for Windows PowerShell users

The provided scripts are POSIX-style shell scripts. On Windows you can either:
- Run them in Git Bash or WSL, or
- Manually run the Python test harnesses using the commands in each project's README.

Where to look for outputs

- Project_A_PreFix/results/results_pre.json
- Project_B_PostFix/results/results_post.json
- results/aggregated_metrics.json
- Project_A_PreFix/logs/
- Project_B_PostFix/logs/

Limitations

- The scripts are designed for local experiments and use the Flask built-in server to simulate worker behavior. For production-like crashes and isolation, consider using Gunicorn with multiple worker processes or containers.
- The app-level fix prevents unhandled Flask exceptions from crashing the Python process, but it cannot fully protect against OS-level OOMs or kernel-level crashes.

If you want a Docker-based reproducible run, I can add Dockerfiles for both projects.
