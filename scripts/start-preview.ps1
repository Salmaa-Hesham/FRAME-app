# Start the existing Windows development environment without keeping terminals open.
$ErrorActionPreference = "Stop"
$taskProjectRoot = Split-Path -Parent $PSScriptRoot
$taskPython = Join-Path $taskProjectRoot ".venv/Scripts/python.exe"
$taskVite = Join-Path $taskProjectRoot "frontend/node_modules/vite/bin/vite.js"
$taskLogs = Join-Path $taskProjectRoot "logs"

foreach ($taskRequiredFile in @($taskPython, $taskVite, (Join-Path $taskProjectRoot ".env"))) {
    if (-not (Test-Path -LiteralPath $taskRequiredFile)) {
        throw "Missing $taskRequiredFile. Complete the local setup described in README.md first."
    }
}
$taskNode = (Get-Command node -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source

function Test-PreviewPage {
    param([string]$Url, [string]$ExpectedText = "")
    try {
        $taskResponse = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
        return ($taskResponse.StatusCode -eq 200 -and (!$ExpectedText -or $taskResponse.Content -match $ExpectedText))
    } catch {
        return $false
    }
}

function Test-PreviewPort {
    param([int]$Port)
    $taskClient = New-Object System.Net.Sockets.TcpClient
    try {
        $taskConnected = $taskClient.ConnectAsync("127.0.0.1", $Port).Wait(500)
        return ($taskConnected -and $taskClient.Connected)
    } catch {
        return $false
    } finally {
        $taskClient.Dispose()
    }
}

function Start-PreviewService {
    param([string]$Name, [int]$Port, [string]$Executable, [string[]]$TaskArguments, [string]$Url, [string]$ExpectedText = "")
    if (Test-PreviewPort -Port $Port) {
        if (Test-PreviewPage -Url $Url -ExpectedText $ExpectedText) {
            Write-Host "$Name is already running on port $Port."
            return
        }
        throw "Port $Port is in use, but the expected $Name page is unavailable. Inspect that process before starting another server."
    }

    New-Item -ItemType Directory -Path $taskLogs -Force | Out-Null
    $taskStamp = Get-Date -Format "yyyyMMdd-HHmmss-fff"
    $taskStdout = Join-Path $taskLogs "$Name-$taskStamp.stdout.log"
    $taskStderr = Join-Path $taskLogs "$Name-$taskStamp.stderr.log"
    $taskProcess = Start-Process -FilePath $Executable -ArgumentList $TaskArguments -WorkingDirectory $taskProjectRoot `
        -WindowStyle Hidden -RedirectStandardOutput $taskStdout -RedirectStandardError $taskStderr -PassThru

    $taskDeadline = [DateTime]::UtcNow.AddSeconds(30)
    do {
        if (Test-PreviewPage -Url $Url -ExpectedText $ExpectedText) {
            Write-Host "$Name started (PID $($taskProcess.Id)). Logs: $taskStdout and $taskStderr"
            return
        }
        $taskProcess.Refresh()
        if ($taskProcess.HasExited) { break }
        Start-Sleep -Milliseconds 250
    } while ([DateTime]::UtcNow -lt $taskDeadline)
    throw "$Name did not become ready. Inspect $taskStdout and $taskStderr."
}

Start-PreviewService -Name "api" -Port 8001 -Executable $taskPython `
    -TaskArguments @("backend/manage.py", "runserver", "127.0.0.1:8001", "--noreload") -Url "http://127.0.0.1:8001/healthz/"
Start-PreviewService -Name "frontend" -Port 5174 -Executable $taskNode `
    -TaskArguments @("frontend/node_modules/vite/bin/vite.js", "frontend", "--host", "127.0.0.1", "--port", "5174", "--strictPort") `
    -Url "http://127.0.0.1:5174/" -ExpectedText "<title>FRAME"

if (-not (Test-PreviewPage -Url "http://127.0.0.1:5174/roadmap.html" -ExpectedText "DevOps roadmap")) {
    throw "The frontend is running, but roadmap.html is unavailable. Check frontend/public/roadmap.html."
}
Write-Host ""
Write-Host "FRAME:   http://127.0.0.1:5174/"
Write-Host "Roadmap: http://127.0.0.1:5174/roadmap.html"
Write-Host "Servers run in the background until stopped or Windows restarts. They are available only on this computer."
