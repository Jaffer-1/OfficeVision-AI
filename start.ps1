$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting OfficeVision AI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backend = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory (Join-Path $root "backend") -PassThru

Write-Host "Starting OfficeVision AI Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
$frontend = Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $root "frontend") -PassThru

Write-Host "Press Ctrl+C or close windows to stop servers."
Wait-Process -Id $backend.Id, $frontend.Id
