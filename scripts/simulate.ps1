param(
    [int]$Count = 200,
    [double]$AnomalyRate = 0.10,
    [int]$Seed = 42
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
& '.venv\Scripts\python.exe' -m simulator.generate_events --api-url http://localhost:8000/api/v1 --count $Count --anomaly-rate $AnomalyRate --seed $Seed
