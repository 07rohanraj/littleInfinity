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

$python = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } elseif (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { $null }
if (-not $python) {
  Write-Error "Python not found on PATH (expected python or py)."
}
$pythonArgs = @()
if ($python -eq "py") { $pythonArgs = @("-3") }

$env:LI_DATABASE_URL = $DatabaseUrl
$env:LI_TEST_DATABASE = "1"
$env:PYTHONPATH = "backend/src"

Write-Host "Running Alembic upgrade head..."
& $python @pythonArgs -m alembic -c backend/alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Alembic downgrade base..."
& $python @pythonArgs -m alembic -c backend/alembic.ini downgrade base
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Alembic upgrade head..."
& $python @pythonArgs -m alembic -c backend/alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Running Postgres-gated integration tests..."
& $python @pythonArgs -m pytest -q tests/integration/test_core_db_jobs_postgres_gate.py
exit $LASTEXITCODE
