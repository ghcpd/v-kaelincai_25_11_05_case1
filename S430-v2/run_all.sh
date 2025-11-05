#!/usr/bin/env bash
set -e
ROOT=$(pwd)
# Setup venv and install dependencies for both projects
cd Project_A_PreFix
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
# run pre-fix tests
bash run_tests.sh
# Save results
cp tests/results_pre.json ../results/results_pre.json || true

# Now post-fix
cd ../Project_B_PostFix
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
bash run_tests.sh
cp tests/results_post.json ../results/results_post.json || true

# Create compare report
python ../scripts/generate_compare.py
