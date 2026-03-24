$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$setupScript = Join-Path $PSScriptRoot "setup.ps1"
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"
$pythonExe = Join-Path $root "backend\.venv\Scripts\python.exe"

& $setupScript

Start-Process powershell -ArgumentList @(
  '-NoExit',
  '-Command',
  "Set-Location '$backendDir'; & '$pythonExe' -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
)

Start-Process powershell -ArgumentList @(
  '-NoExit',
  '-Command',
  "Set-Location '$frontendDir'; npm run dev"
)

Write-Host "Frontend: http://127.0.0.1:5173"
Write-Host "Backend:  http://127.0.0.1:8000"
Write-Host "Health:   http://127.0.0.1:8000/health"