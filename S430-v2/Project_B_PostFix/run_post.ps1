# PowerShell script to run post-fix tests on Windows
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $Root
python src\fixed_upload.py &
Start-Sleep -Seconds 1
python tests\test_post_fix.py
Pop-Location
