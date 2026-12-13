$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
& .\.venv\Scripts\python.exe -m pytest backend -q
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Push-Location frontend
try {
    npm.cmd test
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    npm.cmd run build
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }

