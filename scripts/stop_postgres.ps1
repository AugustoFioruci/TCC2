$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PgCtl = 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe'
$DataDir = Join-Path $ProjectRoot 'runtime\postgres-data'

if (Test-Path -LiteralPath (Join-Path $DataDir 'postmaster.pid')) {
    & $PgCtl -D $DataDir stop -m fast
    Write-Host 'PostgreSQL do TCC encerrado. Os dados foram preservados.' -ForegroundColor Green
}
else {
    Write-Host 'PostgreSQL do TCC já está parado.'
}
