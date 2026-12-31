param()
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $repoRoot "apps/web")
try {
    Write-Host "Running web typecheck..."
    npm run typecheck
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "Running web tests..."
    npm test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "Running production build..."
    npm run build
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
