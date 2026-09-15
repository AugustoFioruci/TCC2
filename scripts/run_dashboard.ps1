$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
& '.venv\Scripts\python.exe' -m streamlit run dashboard\app.py --server.address 127.0.0.1 --server.port 8501
