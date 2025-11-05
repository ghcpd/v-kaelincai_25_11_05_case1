# PowerShell script to run pre-fix tests on Windows
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $Root
python src\buggy_upload.py &
Start-Sleep -Seconds 1
python tests\test_pre_fix.py
Pop-Location
