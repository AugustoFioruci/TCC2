$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

if (-not (Get-Command uv.exe -ErrorAction SilentlyContinue)) {
    throw 'O gerenciador uv não foi encontrado no PATH.'
}

if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    uv venv --python '3.11' .venv
}

uv pip install --python '.venv\Scripts\python.exe' -r requirements.txt
Write-Host 'Ambiente Python preparado em .venv.' -ForegroundColor Green
