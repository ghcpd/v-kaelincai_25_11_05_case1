#!/usr/bin/env bash
# Setup script for Project_A_PreFix - creates virtualenv and installs dependencies
set -e

python -m venv .venv
. .venv/Scripts/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "Project A environment setup complete. Activate with: . .venv/Scripts/activate"