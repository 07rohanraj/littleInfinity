param(
    [int]$WaitForProcessId = 0,
    [int]$NoProgressLimit = 3
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$handoffPath = Join-Path $projectRoot 'opencode/HANDOFF.json'
$workLogPath = Join-Path $projectRoot 'opencode/WORK_LOG.md'
$statusPath = Join-Path $env:TEMP 'littleInfinity-opencode-continuation.json'
$agentCommand = (Get-Command opencode -ErrorAction Stop).Source
$continuationPrompt = @'
Continue the littleInfinity project in this same session. Read the current AGENTS.md, Codex/WORK_ORDER.md, Codex/TASK_BACKLOG.md, and opencode/HANDOFF.json. Finish any task marked working, then prioritize the current work order's concrete correction before new feature slices. Do not repeat a completed safety slice or restore removed fake-job behavior. Choose another useful task from Rohan, the backlog, Codex suggestions, or your own judgment after the correction or when its next step needs an unavailable tool. Codex assignment and review are not permission gates. Ordinary local toolchain and dependency setup, including Python 3.13, Node, uv, lockfiles, and isolated synthetic migrations, is authorized. Keep personal-data, spending, deletion, Git-history, and external-deployment decisions within the documented boundaries. At each task boundary update opencode/WORK_LOG.md and opencode/HANDOFF.json, then keep working. If one task cannot proceed, choose another useful task. If all remaining work needs a personal decision or an unavailable capability, record that precisely and explain it once. Do not repeat an old PLAT-001 blocked claim as a reason to idle.
'@

function Write-RunnerStatus {
    param([string]$State, [int]$ExitCode, [int]$NoProgressCount)
    $handoff = $null
    try {
        $handoff = Get-Content -LiteralPath $handoffPath -Raw | ConvertFrom-Json
    } catch {
        $handoff = $null
    }
    [pscustomobject]@{
        state = $State
        updated_at_utc = [DateTime]::UtcNow.ToString('o')
        runner_pid = $PID
        handoff_task_id = if ($handoff) { $handoff.task_id } else { $null }
        handoff_status = if ($handoff) { $handoff.status } else { $null }
        last_exit_code = $ExitCode
        no_progress_count = $NoProgressCount
    } | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding utf8
}

if ($WaitForProcessId -gt 0) {
    Write-RunnerStatus -State 'waiting_for_existing_session' -ExitCode 0 -NoProgressCount 0
    try {
        Wait-Process -Id $WaitForProcessId -ErrorAction Stop
    } catch [Microsoft.PowerShell.Commands.ProcessCommandException] {
        # The earlier session already exited.
    }
}

Set-Location -LiteralPath $projectRoot
$noProgressCount = 0
while ($true) {
    $beforeHandoff = (Get-Item -LiteralPath $handoffPath).LastWriteTimeUtc
    $beforeWorkLog = (Get-Item -LiteralPath $workLogPath).LastWriteTimeUtc
    Write-RunnerStatus -State 'running' -ExitCode 0 -NoProgressCount $noProgressCount

    try {
        & $agentCommand run --continue $continuationPrompt *> $null
        $agentExitCode = $LASTEXITCODE
    } catch {
        Write-RunnerStatus -State 'launcher_error' -ExitCode 1 -NoProgressCount $noProgressCount
        break
    }
    if ($agentExitCode -ne 0) {
        Write-RunnerStatus -State 'service_or_tool_limit' -ExitCode $agentExitCode -NoProgressCount $noProgressCount
        break
    }

    $afterHandoff = (Get-Item -LiteralPath $handoffPath).LastWriteTimeUtc
    $afterWorkLog = (Get-Item -LiteralPath $workLogPath).LastWriteTimeUtc
    if ($afterHandoff -gt $beforeHandoff -or $afterWorkLog -gt $beforeWorkLog) {
        $noProgressCount = 0
    } else {
        $noProgressCount++
    }
    if ($noProgressCount -ge $NoProgressLimit) {
        Write-RunnerStatus -State 'no_progress' -ExitCode 0 -NoProgressCount $noProgressCount
        break
    }
    Start-Sleep -Seconds 5
}
