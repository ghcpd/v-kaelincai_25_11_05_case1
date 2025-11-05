# PowerShell version of run_all (Windows)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $root
# Setup and run Project A
python -m venv .venv-a
.\.venv-a\Scripts\Activate.ps1
pip install -r Project_A_PreFix\requirements.txt
.
Start-Process -NoNewWindow -FilePath python -ArgumentList 'Project_A_PreFix\src\buggy_upload.py'
Start-Sleep -Seconds 1
python Project_A_PreFix\tests\test_pre_fix.py
Stop-Process -Force -Name python

# Project B
python -m venv .venv-b
.\.venv-b\Scripts\Activate.ps1
pip install -r Project_B_PostFix\requirements.txt
Start-Process -NoNewWindow -FilePath python -ArgumentList 'Project_B_PostFix\src\fixed_upload.py'
Start-Sleep -Seconds 1
python Project_B_PostFix\tests\test_post_fix.py
Stop-Process -Force -Name python

# Generate comparison
python scripts\generate_compare.py

Pop-Location
