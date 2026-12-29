param([switch]$SQLite)
$ErrorActionPreference = "Stop"
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
$taskTarget = Join-Path $taskProjectRoot ".env"
if (Test-Path -LiteralPath $taskTarget) { throw ".env already exists. Edit the existing file to preserve your configuration." }
$taskBytes = New-Object byte[] 48
$taskRandom = [Security.Cryptography.RandomNumberGenerator]::Create()
$taskRandom.GetBytes($taskBytes)
$taskSecret = [Convert]::ToBase64String($taskBytes).TrimEnd("=").Replace("+","-").Replace("/","_")
$taskRandom.GetBytes($taskBytes)
$taskPassword = ([BitConverter]::ToString($taskBytes)).Replace("-","").ToLower().Substring(0,40)
$taskTemplate = Get-Content -LiteralPath (Join-Path $taskProjectRoot ".env.example") -Raw
$taskTemplate = $taskTemplate.Replace("dev-replace-with-a-generated-random-secret-before-use",$taskSecret).Replace("frame-local-development-only",$taskPassword)
if ($SQLite) {
    $taskTemplate = $taskTemplate.Replace("USE_SQLITE=0","USE_SQLITE=1").Replace("REDIS_URL=redis://localhost:6379/0","REDIS_URL=").Replace("CELERY_TASK_ALWAYS_EAGER=0","CELERY_TASK_ALWAYS_EAGER=1")
}
[IO.File]::WriteAllText($taskTarget,$taskTemplate,[Text.UTF8Encoding]::new($false))
$taskRandom.Dispose()
Write-Host "Created .env with generated local secrets. This file is ignored by Git."

