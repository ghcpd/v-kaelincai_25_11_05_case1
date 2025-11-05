# Crash/Exception Detection and Mitigation Experiment

This repository contains two projects demonstrating a Flask file-upload crash scenario and a hardened fix. The goal is to show that the Post-Fix implementation returns graceful errors (HTTP 413) and prevents process crashes that occur in the Pre-Fix implementation.

See `test_data.json` for the canonical test cases.

How to run

- Run everything (POSIX shell):
  - bash run_all.sh

- Or run projects individually:
  - Project A (Pre-Fix):
    - cd Project_A_PreFix
    - bash setup.sh
    - bash run_tests.sh

  - Project B (Post-Fix):
    - cd Project_B_PostFix
    - bash setup.sh
    - bash run_tests.sh

Scripts

- `run_all.sh` - master orchestrator
- `Project_A_PreFix/run_tests.sh` - runs pre-fix tests
- `Project_B_PostFix/run_tests.sh` - runs post-fix tests

Notes

- On Windows, run scripts in Git Bash or adapt commands for PowerShell.
- The built-in Flask server is used to simulate worker crashes; results are for demonstration and testing only.

If you want Dockerized runs or more robust load testing (e.g., using locust), tell me and I'll add them.
