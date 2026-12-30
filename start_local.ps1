$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting Chan Pro (Python + FastAPI + Vue 3) on http://127.0.0.1:8088 ..." -ForegroundColor Cyan
Set-Location $root
& "$root\backend\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8088
