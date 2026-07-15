[CmdletBinding()]
param([switch]$SkipE2E)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path

Push-Location (Join-Path $root 'backend')
try {
    python -m compileall -q app
    if ($LASTEXITCODE) { throw 'Backend compilation failed' }
    pytest -q
    if ($LASTEXITCODE) { throw 'Backend tests failed' }
    python (Join-Path $root '.agents\skills\write-safe-migration\scripts\check_migration_chain.py')
    if ($LASTEXITCODE) { throw 'Migration chain validation failed' }
    python scripts/export_openapi.py
    if ($LASTEXITCODE) { throw 'OpenAPI export failed' }
    & (Join-Path $root 'backend\scripts\test_postgres_migrations.ps1')
    if ($LASTEXITCODE) { throw 'PostgreSQL migration rehearsal failed' }
} finally { Pop-Location }

Push-Location (Join-Path $root 'client')
try {
    npm run lint
    if ($LASTEXITCODE) { throw 'Frontend lint failed' }
    npm run typecheck
    if ($LASTEXITCODE) { throw 'Frontend typecheck failed' }
    npm test
    if ($LASTEXITCODE) { throw 'Frontend tests failed' }
    npm run contracts:check
    if ($LASTEXITCODE) { throw 'API contract drift detected' }
    npm run build
    if ($LASTEXITCODE) { throw 'Frontend build failed' }
    if (-not $SkipE2E) {
        npm run test:e2e
        if ($LASTEXITCODE) { throw 'Frontend E2E tests failed' }
    }
} finally { Pop-Location }

Write-Host 'All selected MTO360 release gates passed.' -ForegroundColor Green
