$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
$PgCtl = Join-Path $PgBin 'pg_ctl.exe'
$PgIsReady = Join-Path $PgBin 'pg_isready.exe'
$DataDir = Join-Path $ProjectRoot 'runtime\postgres-data'
$LogFile = Join-Path $ProjectRoot 'runtime\postgres.log'
$Port = 55432

if (-not (Test-Path -LiteralPath (Join-Path $DataDir 'PG_VERSION'))) {
    throw 'PostgreSQL do TCC ainda não foi configurado. Execute scripts\setup_local.ps1.'
}

& $PgIsReady -h 127.0.0.1 -p $Port -q
if ($LASTEXITCODE -eq 0) {
    Write-Host 'PostgreSQL do TCC já está ativo.'
    return
}

& $PgCtl -D $DataDir -l $LogFile -o "-p $Port -h 127.0.0.1" start
if ($LASTEXITCODE -ne 0) {
    throw "Falha ao iniciar PostgreSQL. Consulte $LogFile"
}
Write-Host 'PostgreSQL do TCC iniciado na porta 55432.' -ForegroundColor Green
