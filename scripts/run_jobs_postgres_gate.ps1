param(
  [string]$DatabaseUrl = $env:LI_TEST_DATABASE_URL
)

$ErrorActionPreference = "Stop"
if (-not $DatabaseUrl) {
  Write-Error "Set LI_TEST_DATABASE_URL (or pass -DatabaseUrl) to an isolated PostgreSQL test database."
}
if ($DatabaseUrl -notmatch '^postgres(ql)?(\+psycopg)?://') {
  Write-Error "DatabaseUrl must be a PostgreSQL URL."
}
if ($env:LI_ALLOW_DESTRUCTIVE_DB_TESTS -ne "1") {
  Write-Error "Refusing destructive DB gate without LI_ALLOW_DESTRUCTIVE_DB_TESTS=1."
}
$dbName = ([uri]$DatabaseUrl).AbsolutePath.TrimStart('/')
if (-not $dbName) {
  Write-Error "Database name is required in DatabaseUrl."
}
if ($dbName.ToLower() -in @('postgres','template0','template1','littleinfinity','production')) {
  Write-Error "Refusing destructive DB gate against a non-test database name."
}
if ($dbName.ToLower() -notmatch '(^|[^a-z0-9])(test|gate)([^a-z0-9]|$)') {
  Write-Error "Database name must contain an explicit test/gate marker."
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $repoRoot "backend/.venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
  $venvPython = Join-Path $repoRoot "backend/.venv/bin/python"
}
$python = $null
$pythonArgs = @()
if ($env:LI_PYTHON) {
  $python = $env:LI_PYTHON
} elseif (Test-Path -LiteralPath $venvPython) {
  $python = $venvPython
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
  $python = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
  $python = "py"
  $pythonArgs = @("-3")
} else {
  Write-Error "Python not found (set LI_PYTHON or create backend/.venv)."
}

$env:LI_DATABASE_URL = $DatabaseUrl
$env:LI_TEST_DATABASE_URL = $DatabaseUrl
$env:LI_TEST_DATABASE = "1"
$env:PYTHONPATH = Join-Path $repoRoot "backend/src"
$alembicConfig = Join-Path $repoRoot "backend/alembic.ini"

Write-Host "Using Python: $python"
Write-Host "Running Alembic upgrade head..."
& $python @pythonArgs -m alembic -c $alembicConfig upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Alembic downgrade base..."
& $python @pythonArgs -m alembic -c $alembicConfig downgrade base
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Alembic upgrade head..."
& $python @pythonArgs -m alembic -c $alembicConfig upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Postgres-gated integration tests..."
$tests = @(
  (Join-Path $repoRoot "tests/integration/test_core_db_jobs_postgres_gate.py"),
  (Join-Path $repoRoot "tests/integration/test_job_concurrency_postgres.py"),
  (Join-Path $repoRoot "tests/integration/test_document_unit_replay.py"),
  (Join-Path $repoRoot "tests/integration/test_processing_cursor_freshness.py"),
  (Join-Path $repoRoot "tests/integration/test_identity_view_freshness.py")
)
$baseTemp = Join-Path ([System.IO.Path]::GetTempPath()) "opencode\pytest-gate-$PID"
New-Item -ItemType Directory -Path $baseTemp -Force | Out-Null
& $python @pythonArgs -m pytest -q -k "not sqlite" --basetemp=$baseTemp @tests
$testExit = $LASTEXITCODE
Remove-Item -LiteralPath $baseTemp -Recurse -Force -ErrorAction SilentlyContinue
exit $testExit
