[CmdletBinding()]
param([string]$Image = 'postgres:13-alpine')

$ErrorActionPreference = 'Stop'
$backend = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$name = 'mto360-migration-' + [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
$oldDatabaseUrl = $env:DATABASE_URL

try {
    docker version --format '{{.Server.Version}}' | Out-Null
    if ($LASTEXITCODE) { throw 'Docker is required for PostgreSQL migration tests' }
    docker run -d --name $name `
        -e POSTGRES_USER=mto360_test `
        -e POSTGRES_PASSWORD=mto360_test_password `
        -e POSTGRES_DB=mto360_test `
        -p 127.0.0.1::5432 `
        --health-cmd='pg_isready -U mto360_test -d mto360_test' `
        --health-interval=2s --health-timeout=2s --health-retries=30 `
        $Image | Out-Null
    if ($LASTEXITCODE) { throw 'Could not start PostgreSQL migration container' }

    $deadline = (Get-Date).AddSeconds(75)
    do {
        Start-Sleep -Seconds 2
        $health = docker inspect --format '{{.State.Health.Status}}' $name 2>$null
    } while ($health -ne 'healthy' -and (Get-Date) -lt $deadline)
    if ($health -ne 'healthy') { throw "PostgreSQL did not become healthy: $health" }

    $port = ((docker port $name 5432/tcp) -split ':')[-1]
    $env:DATABASE_URL = "postgresql+asyncpg://mto360_test:mto360_test_password@127.0.0.1:$port/mto360_test"
    Push-Location $backend
    try {
        python scripts/generate_empty_baseline.py --check
        if ($LASTEXITCODE) { throw 'Frozen baseline drift check failed' }
        python -m alembic upgrade head
        if ($LASTEXITCODE) { throw 'Alembic empty-database upgrade failed' }
    } finally { Pop-Location }

    $head = docker exec $name psql -U mto360_test -d mto360_test -Atc 'select version_num from alembic_version'
    $tables = [int](docker exec $name psql -U mto360_test -d mto360_test -Atc "select count(*) from information_schema.tables where table_schema='public'")
    $foreignKeys = [int](docker exec $name psql -U mto360_test -d mto360_test -Atc "select count(*) from information_schema.table_constraints where constraint_schema='public' and constraint_type='FOREIGN KEY'")
    $immutableTriggers = [int](docker exec $name psql -U mto360_test -d mto360_test -Atc "select count(*) from information_schema.triggers where trigger_schema='public' and (trigger_name like 'trg_%_immutable' or trigger_name in ('trg_journals_protected','trg_journal_entries_protected'))")
    $attachmentTable = [int](docker exec $name psql -U mto360_test -d mto360_test -Atc "select count(*) from information_schema.tables where table_schema='public' and table_name='attachments'")
    $identityColumns = [int](docker exec $name psql -U mto360_test -d mto360_test -Atc "select count(*) from information_schema.columns where table_schema='public' and table_name='users' and column_name in ('identity_provider','external_subject')")
    if ($head -ne 'identity_attachments') { throw "Unexpected Alembic head: $head" }
    if ($tables -lt 71) { throw "Expected at least 71 application tables, found $tables" }
    if ($foreignKeys -lt 100) { throw "Expected at least 100 foreign keys, found $foreignKeys" }
    if ($immutableTriggers -lt 5) { throw "Expected five immutable-ledger triggers, found $immutableTriggers" }
    if ($attachmentTable -ne 1 -or $identityColumns -ne 2) { throw 'Identity/attachment schema contract is incomplete' }
    docker exec $name psql -U mto360_test -d mto360_test -v ON_ERROR_STOP=1 -c "insert into audit_events (occurred_at, action, entity_type, entity_public_id) values (now(), 'migration.test', 'test', '00000000-0000-0000-0000-000000000000')" | Out-Null
    # The rejected UPDATE is the assertion. Temporarily relax PowerShell's
    # native-stderr promotion so PostgreSQL's expected ERROR can be inspected
    # through its exit code without aborting the surrounding try/finally.
    $previousErrorAction = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        docker exec $name psql -U mto360_test -d mto360_test -v ON_ERROR_STOP=1 -c "update audit_events set action='tampered' where action='migration.test'" 2>&1 | Out-Null
        $tamperExitCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousErrorAction
    }
    if ($tamperExitCode -eq 0) { throw 'Append-only audit trigger allowed a direct update' }
    Write-Host "PostgreSQL migration rehearsal passed: head=$head tables=$tables foreign_keys=$foreignKeys immutable_triggers=$immutableTriggers" -ForegroundColor Green
} finally {
    if ($null -eq $oldDatabaseUrl) { Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue } else { $env:DATABASE_URL = $oldDatabaseUrl }
    docker rm -f $name 2>$null | Out-Null
}
