$ErrorActionPreference = 'Stop'
$rootDir = Split-Path $PSScriptRoot
$body = Get-Content -Raw (Join-Path $rootDir 'experiments\quick-demo.json')
$base = 'http://127.0.0.1:8000/api'
$job = Invoke-RestMethod "$base/benchmarks" -Method Post -ContentType 'application/json' -Body $body
do {
    Start-Sleep 1
    $run = Invoke-RestMethod "$base/benchmarks/$($job.id)/progress"
    Write-Progress -Activity 'Offline demonstration' -Status "$($run.status) $($run.completed)/$($run.total)" -PercentComplete (100*$run.completed/$run.total)
} while ($run.status -in 'queued','running','cancelling')
if ($run.status -ne 'completed') { throw "Demo ended with $($run.status) $($run.error)" }
$result = Invoke-RestMethod "$base/benchmarks/$($job.id)"
$result.rows | Select-Object task_id,mode,@{Name='Initial';Expression={$_.initial_held.passed}},@{Name='Final';Expression={$_.final_held.passed}}
Write-Host "Offline demonstration - simulated LLM responses. JSON export at $base/export/$($job.id)"

