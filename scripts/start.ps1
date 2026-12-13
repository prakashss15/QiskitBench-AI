$ErrorActionPreference = 'Stop'
$rootDir = Split-Path $PSScriptRoot
$pythonExe = Join-Path $rootDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pythonExe)) { throw 'Run scripts\setup.ps1 first.' }
$envFile = Join-Path $rootDir 'backend\.env'
if ((Test-Path $envFile) -and (Select-String -Path $envFile -Pattern '^QISKITBENCH_DOCKER=1' -Quiet)) {
    $dockerExe = (Get-Command docker -ErrorAction SilentlyContinue).Source
    if (!$dockerExe) { $dockerExe = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe' }
    & $dockerExe image inspect qiskitbench-worker:local *> $null
    if ($LASTEXITCODE) {
        Write-Warning 'QISKITBENCH_DOCKER=1 but Docker Desktop is not running or the worker image is missing. Start Docker Desktop, or run: docker compose --profile worker build worker'
    }
}
$apiProcess = Start-Process -FilePath $pythonExe -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory (Join-Path $rootDir 'backend') -PassThru -WindowStyle Hidden
try {
    $ready = $false
    for ($i=0; $i -lt 60; $i++) {
        if ($apiProcess.HasExited) { throw 'Backend exited. Check port 8000 or run Uvicorn in a terminal for diagnostics.' }
        try { $ready = (Invoke-RestMethod 'http://127.0.0.1:8000/api/health').status -eq 'ok' } catch {}
        if ($ready) { break }
        Start-Sleep -Milliseconds 500
    }
    if (!$ready) { throw 'Backend readiness check timed out.' }
    Push-Location (Join-Path $rootDir 'frontend')
    try { npm.cmd run dev } finally { Pop-Location }
} finally {
    if (!$apiProcess.HasExited) { Stop-Process -Id $apiProcess.Id }
}

