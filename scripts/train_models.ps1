param(
    [int]$Rows = 15000,
    [double]$AnomalyRate = 0.08,
    [int]$Seed = 42
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
& '.venv\Scripts\python.exe' -m ml.train --rows $Rows --anomaly-rate $AnomalyRate --seed $Seed --register
