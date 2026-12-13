$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
if (!(Test-Path '.venv\Scripts\python.exe')) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE) { throw 'Install 64-bit Python 3.11 and its Windows launcher.' }
}
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if ($LASTEXITCODE) { throw 'Python dependency installation failed.' }
Push-Location frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE) { throw 'Frontend dependency installation failed.' }
} finally { Pop-Location }
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
Write-Host 'Dependencies installed. Run .\scripts\start.ps1.'

