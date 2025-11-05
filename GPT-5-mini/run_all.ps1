# PowerShell master script to run the full experiment on Windows
Set-StrictMode -Version Latest

Push-Location .\Project_A_PreFix
if (Test-Path .\setup.sh) { Write-Host "Please run setup.sh in Git Bash or create a venv manually." }
.
if (Test-Path .\run_tests.ps1) { .\run_tests.ps1 }
Pop-Location

Copy-Item -Path .\Project_A_PreFix\results\results_pre.json -Destination .\results\ -ErrorAction SilentlyContinue

Push-Location .\Project_B_PostFix
if (Test-Path .\setup.sh) { Write-Host "Please run setup.sh in Git Bash or create a venv manually." }
if (Test-Path .\run_tests.ps1) { .\run_tests.ps1 }
Pop-Location

Copy-Item -Path .\Project_B_PostFix\results\results_post.json -Destination .\results\ -ErrorAction SilentlyContinue

# Aggregate
python - <<'PY'
import json, os
pre = {}
post = {}
try:
    with open('results/results_pre.json') as f:
        pre = json.load(f)
except:
    pass
try:
    with open('results/results_post.json') as f:
        post = json.load(f)
except:
    pass
agg = {
    'pre_summary': pre.get('summary', {}),
    'post_summary': post.get('summary', {}),
}
with open('results/aggregated_metrics.json', 'w') as f:
    json.dump(agg, f, indent=2)
print('Aggregated metrics written to results/aggregated_metrics.json')
PY

Write-Host "Run all complete. See results/ and compare_report.md"