$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
$InitDb = Join-Path $PgBin 'initdb.exe'
$PgCtl = Join-Path $PgBin 'pg_ctl.exe'
$PgIsReady = Join-Path $PgBin 'pg_isready.exe'
$Psql = Join-Path $PgBin 'psql.exe'
$Createdb = Join-Path $PgBin 'createdb.exe'
$DataDir = Join-Path $ProjectRoot 'runtime\postgres-data'
$LogFile = Join-Path $ProjectRoot 'runtime\postgres.log'
$Port = 55432
$AppUser = 'tcc_rfid_user'
$AppPassword = 'tcc_rfid_local'

if (-not (Test-Path -LiteralPath $InitDb)) {
    throw 'PostgreSQL 18 não foi encontrado no caminho esperado.'
}

$PasswordFile = $null
if (-not (Test-Path -LiteralPath (Join-Path $DataDir 'PG_VERSION'))) {
    New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
    $PasswordFile = New-TemporaryFile
    try {
        Set-Content -LiteralPath $PasswordFile.FullName -Value $AppPassword -NoNewline
        & $InitDb -D $DataDir --username=$AppUser --pwfile=$($PasswordFile.FullName) --auth-host=scram-sha-256 --auth-local=scram-sha-256 --encoding=UTF8 --locale=C
        if ($LASTEXITCODE -ne 0) {
            throw 'Falha ao inicializar a instância PostgreSQL exclusiva do TCC.'
        }
    }
    finally {
        if ($PasswordFile) {
            Remove-Item -LiteralPath $PasswordFile.FullName -Force -ErrorAction SilentlyContinue
        }
    }
}

& $PgIsReady -h 127.0.0.1 -p $Port -q
if ($LASTEXITCODE -ne 0) {
    & $PgCtl -D $DataDir -l $LogFile -o "-p $Port -h 127.0.0.1" start
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao iniciar o PostgreSQL exclusivo do TCC. Consulte $LogFile"
    }
    $Ready = $false
    for ($Attempt = 0; $Attempt -lt 20; $Attempt++) {
        & $PgIsReady -h 127.0.0.1 -p $Port -q
        if ($LASTEXITCODE -eq 0) {
            $Ready = $true
            break
        }
        Start-Sleep -Seconds 1
    }
    if (-not $Ready) {
        throw 'A instância PostgreSQL do TCC não ficou pronta.'
    }
}

$env:PGPASSWORD = $AppPassword
try {
    $DatabaseOutput = & $Psql -h 127.0.0.1 -p $Port -U $AppUser -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='tcc_rfid'"
    $DatabaseExists = (($DatabaseOutput | Out-String).Trim())
    if ($DatabaseExists -ne '1') {
        & $Createdb -h 127.0.0.1 -p $Port -U $AppUser -O $AppUser tcc_rfid
        if ($LASTEXITCODE -ne 0) {
            throw 'Falha ao criar o banco tcc_rfid.'
        }
    }
}
finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}

if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}

Write-Host "PostgreSQL exclusivo preparado na porta $Port, banco tcc_rfid." -ForegroundColor Green
