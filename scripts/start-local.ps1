param([ValidateSet('Default','Live','Mock')][string] $OwnerTrial = 'Default')

$ErrorActionPreference = 'Stop'
# Interactive launcher must never inherit an automated test budget.
$env:PPAASS_AI_AUTOMATED_TEST = 'false'
Set-Location (Split-Path -Parent $PSScriptRoot)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
$env:PYTHONPATH = 'backend'
$env:PPAASS_PDF_CORPUS_DIR = Join-Path (Get-Location) 'data/local-dry-run-corpus'
$env:PPAASS_DOCUMENT_STORAGE_DIR = Join-Path (Get-Location) 'data/local-dry-run-documents'
if ($OwnerTrial -ne 'Default') {
    $listeners = [System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($listeners.Port -contains 8000 -or $listeners.Port -contains 5173) {
        throw 'Stop the previous workspace first. Ports 8000 and 5173 must be free.'
    }
    $env:PPAASS_WORKFLOW_URL = 'http://127.0.0.1:8000'
    $env:PPAASS_LOCAL_PROJECT_ID = 'owner-v1-live'
    if ($OwnerTrial -eq 'Mock') {
        $env:PPAASS_LOCAL_PROJECT_ID = 'owner-v4-mock'
        $env:PPAASS_AI_MODE = 'mock'
        $env:PPAASS_AI_LIVE_AUTHORIZED = 'false'
        # Empty settings fall back to .env. Mask even a configured LIVE key.
        $env:PPAASS_OPENAI_API_KEY = 'disabled-for-owner-mock'
        $env:PPAASS_KNOWLEDGE_POLICY_VERSION = 'v1'
    }
}
function Invoke-FrontendNpm([string[]] $NpmArgs) {
    $inheritedKey = $env:PPAASS_OPENAI_API_KEY
    try {
        $env:PPAASS_OPENAI_API_KEY = $null
        npm.cmd @NpmArgs
        Check-Exit
    } finally { $env:PPAASS_OPENAI_API_KEY = $inheritedKey }
}
# Prefer a working Windows Docker CLI; otherwise use the selected/default WSL distro.
$dockerReady = $false
if (Get-Command docker -ErrorAction SilentlyContinue) {
    try {
        docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
        $dockerReady = ($LASTEXITCODE -eq 0)
    } catch { $dockerReady = $false }
}
if ($dockerReady) {
    docker compose up -d --wait postgres
    Check-Exit
} else {
    if (-not (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
        throw 'Docker is unavailable in Windows and WSL is not installed.'
    }
    $wslArgs = @()
    if ($env:PPAASS_WSL_DISTRO) { $wslArgs += @('-d', $env:PPAASS_WSL_DISTRO) }
    # --cd accepts an absolute Windows path. --exec bypasses the Linux shell,
    # which would otherwise interpret the backslashes in a Windows path.
    $windowsRoot = (Get-Location).Path
    wsl.exe @wslArgs --cd $windowsRoot --exec docker info --format '{{.ServerVersion}}'
    if ($LASTEXITCODE -ne 0) { throw "WSL Docker probe failed (exit $LASTEXITCODE). Check the selected distro and Docker daemon." }
    wsl.exe @wslArgs --cd $windowsRoot --exec docker compose up -d --wait postgres
    if ($LASTEXITCODE -ne 0) { throw "WSL Docker Compose failed (exit $LASTEXITCODE). Check the Compose configuration and PostgreSQL logs." }
}
if (-not (Test-NetConnection localhost -Port 5432 -InformationLevel Quiet)) {
    throw 'PostgreSQL is not reachable from Windows on localhost:5432. Check WSL localhost forwarding and Docker port publishing.'
}
uv sync --locked --extra dev --no-install-project
Check-Exit
# Pydantic reads the root .env in Python. Never import its contents into PowerShell.
$preflight = uv run --locked python scripts/check_local.py --owner $OwnerTrial
Check-Exit
$localConfig = $preflight | ConvertFrom-Json
$env:VITE_ANALYST_ID = $localConfig.analyst
$env:VITE_PROJECT_ID = $localConfig.project
if ($OwnerTrial -eq 'Mock') {
    Write-Host 'V4 MOCK - scripted evidence fixture, no provider, no reload.'
} else {
    Write-Host "Backend mode: $($localConfig.mode) (reload)"
    if ($OwnerTrial -eq 'Live') {
        Write-Host 'v1 LIVE - synthetic data only. Paid manual actions, no automated call cap.'
    }
}
uv run --locked python scripts/prepare_dry_run.py
Check-Exit
uv run --locked alembic upgrade head
Check-Exit
Push-Location frontend
try {
    $stamp = 'node_modules/.ppaass-lock'
    $hash = (Get-FileHash package-lock.json).Hash
    if (-not (Test-Path 'node_modules/.bin/vite.cmd') -or -not (Test-Path $stamp) -or
        (Get-Content $stamp -Raw).Trim() -ne $hash) {
        Invoke-FrontendNpm ci
        Set-Content -Path $stamp -Value $hash
    }
} finally { Pop-Location }
$root = (Get-Location).Path
$backendArgs = @('run','--locked','uvicorn','app.main:app','--host','127.0.0.1','--port','8000','--reload','--reload-dir','backend/app','--reload-include','*.md')
if ($OwnerTrial -eq 'Mock') {
    $backendArgs = @('run','--locked','python','backend/tests/serve_v4_mock.py')
}
$backend = Start-Process -FilePath 'uv' -ArgumentList $backendArgs -WorkingDirectory $root -PassThru -NoNewWindow
try {
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        if ($backend.HasExited) { throw 'Backend exited' }
        try { $null = Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2; $ready = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw 'Backend health check timed out' }
    if ($OwnerTrial -ne 'Default') {
        $headers = @{
            'X-Analyst-ID' = $localConfig.analyst
            'X-Project-ID' = $localConfig.project
            'X-Correlation-ID' = [guid]::NewGuid().ToString()
        }
        $uri = "http://127.0.0.1:8000/api/v1/projects/$($localConfig.project)/analyses/trial/mode"
        $actual = Invoke-RestMethod $uri -Headers $headers -TimeoutSec 5
        if ($actual.configuration -ne 'ready' -or $actual.mode -ne $OwnerTrial -or
            ($OwnerTrial -eq 'Mock' -and $actual.knowledge_policy_version -ne 'v4') -or
            ($OwnerTrial -eq 'Live' -and $actual.knowledge_policy_version)) {
            throw 'Unexpected owner backend. Stop previous services and check .env.'
        }
    }
    Push-Location frontend
    Write-Host 'Open http://127.0.0.1:5173/coach once Vite is ready.'
    try { Invoke-FrontendNpm @("run", "dev", "--", "--host", "127.0.0.1", "--port", "5173", "--strictPort") } finally { Pop-Location }
} finally {
    if (-not $backend.HasExited) { taskkill /PID $backend.Id /T /F | Out-Null }
}
