param([switch]$SQLite, [string]$Python = "python")
$ErrorActionPreference = "Stop"
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskProjectRoot
if (-not (Test-Path -LiteralPath ".venv/Scripts/python.exe")) {
    & $Python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12+ is required." }
}
$taskPython = Join-Path $taskProjectRoot ".venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath ".env")) {
    & (Join-Path $PSScriptRoot "init-env.ps1") -SQLite:$SQLite
} elseif ($SQLite) {
    & $taskPython -c "import pathlib,re;p=pathlib.Path('.env');s=p.read_text();s=re.sub(r'^USE_SQLITE=.*','USE_SQLITE=1',s,flags=re.M);s=re.sub(r'^REDIS_URL=.*','REDIS_URL=',s,flags=re.M);s=re.sub(r'^CELERY_TASK_ALWAYS_EAGER=.*','CELERY_TASK_ALWAYS_EAGER=1',s,flags=re.M);p.write_text(s)"
}
& $taskPython -m pip install -r backend/requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
npm ci --prefix frontend
if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
& $taskPython backend/manage.py migrate --noinput
if ($LASTEXITCODE -ne 0) { throw "Database migration failed. Check .env and the database service." }
& $taskPython backend/manage.py seed_catalog
if ($LASTEXITCODE -ne 0) { throw "Catalog seed failed." }
Write-Host "FRAME is ready. Start the API and frontend in separate terminals; see README.md."

