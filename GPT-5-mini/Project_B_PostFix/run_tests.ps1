# PowerShell wrapper to run Project B tests on Windows
Set-StrictMode -Version Latest

# Activate virtualenv if present
$venvActivate = Join-Path -Path $PSScriptRoot -ChildPath ".venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    . $venvActivate
} else {
    Write-Host "Virtualenv not found. Run setup.sh in Git Bash or create a venv manually."
}

# Ensure working directory
Set-Location $PSScriptRoot

# Run tests
python .\tests\test_post_fix.py

# Collect logs
New-Item -ItemType Directory -Path .\logs -Force | Out-Null
if (Test-Path .\logs\test_post_fix.log) { Copy-Item .\logs\test_post_fix.log -Destination .\logs\ -Force }
if (Test-Path .\src\logs\app_post_fix.log) { Copy-Item .\src\logs\app_post_fix.log -Destination .\logs\ -Force }

Write-Host "Post-Fix tests completed. Results in .\results\results_post.json (if created)"