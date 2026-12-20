$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
function Check-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
$env:PYTHONPATH = 'backend'
$env:PPAASS_AI_MODE = 'mock'
$env:PPAASS_DATABASE_URL = 'postgresql+psycopg://ppaass:ppaass@localhost:5432/ppaass'
$env:PPAASS_PDF_CORPUS_DIR = Join-Path (Get-Location) 'data/local-dry-run-corpus'
$env:PPAASS_DOCUMENT_STORAGE_DIR = Join-Path (Get-Location) 'data/local-dry-run-documents'
$env:VITE_ANALYST_ID = 'analyst-local'
$env:VITE_PROJECT_ID = 'project-local'
# Prefer a working Windows Docker CLI; otherwise use the selected/default WSL distro.
$dockerReady = $false
if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
    $dockerReady = ($LASTEXITCODE -eq 0)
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
    $linuxRoot = (wsl.exe @wslArgs -- wslpath -a -u (Get-Location).Path)
    Check-Exit
    wsl.exe @wslArgs --cd $linuxRoot -- docker info --format '{{.ServerVersion}}'
    Check-Exit
    wsl.exe @wslArgs --cd $linuxRoot -- docker compose up -d --wait postgres
    Check-Exit
}
if (-not (Test-NetConnection localhost -Port 5432 -InformationLevel Quiet)) {
    throw 'PostgreSQL is not reachable from Windows on localhost:5432. Check WSL localhost forwarding and Docker port publishing.'
}
uv sync --locked --extra dev --no-install-project
Check-Exit
uv run --locked python scripts/prepare_dry_run.py
Check-Exit
uv run --locked alembic upgrade head
Check-Exit
Push-Location frontend
try { npm ci; Check-Exit } finally { Pop-Location }
$root = (Get-Location).Path
$backend = Start-Process -FilePath 'uv' -ArgumentList 'run','--locked','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $root -PassThru -NoNewWindow
try {
    $ready = $false
    for ($i=0; $i -lt 30; $i++) {
        if ($backend.HasExited) { throw 'Backend exited' }
        try { $null = Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2; $ready = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw 'Backend health check timed out' }
    Push-Location frontend
    try { npm run dev -- --host 127.0.0.1 --port 5173 --strictPort; Check-Exit } finally { Pop-Location }
} finally {
    if (-not $backend.HasExited) { taskkill /PID $backend.Id /T /F | Out-Null }
}
