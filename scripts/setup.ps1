$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$venvPath = Join-Path $root "backend\.venv"
$pythonExe = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path $pythonExe)) {
  python -m venv $venvPath
}

& $pythonExe -m pip install -r (Join-Path $root "backend\requirements.txt")

if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) {
  npm ci --prefix (Join-Path $root "frontend")
}

Write-Host "Dependencies are ready."