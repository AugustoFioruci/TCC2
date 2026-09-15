$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

& "$PSScriptRoot\setup_python.ps1"
& "$PSScriptRoot\setup_postgres.ps1"
& '.venv\Scripts\python.exe' -m alembic upgrade head

Write-Host 'Configuração local concluída.' -ForegroundColor Green
Write-Host 'Execute scripts\run_api.ps1 e scripts\run_dashboard.ps1 em dois terminais.'
