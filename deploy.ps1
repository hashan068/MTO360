[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$VpsIp,
    [string]$SshUser = "root",
    [string]$SshKeyPath = "",
    [switch]$SkipTests
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

function Invoke-Checked([string]$Label, [scriptblock]$Command) {
    Write-Host "==> $Label" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$Label failed with exit code $LASTEXITCODE" }
}

Invoke-Checked "Validate git repository" { git rev-parse --is-inside-work-tree | Out-Null }
$Sha = (git rev-parse --short=12 HEAD).Trim()
$Dirty = git status --porcelain
if ($Dirty) {
    throw "The worktree is not clean. Commit reviewed changes before creating the immutable release archive."
}
if ((git ls-files) -contains ".env.prod") {
    throw ".env.prod is tracked. Remove it and rotate exposed credentials before deploying."
}
$ForbiddenTracked = git ls-files | Where-Object {
    $_ -match '(^|/)(__pycache__|\.pytest_cache)(/|$)' -or
    $_ -match '\.py[co]$' -or
    $_ -match '(^|/)(db\.sqlite3|[^/]+\.db)$'
}
if ($ForbiddenTracked) {
    $preview = ($ForbiddenTracked | Select-Object -First 10) -join "`n  "
    throw "Generated caches or local databases are tracked and would enter the release archive. Remove them from Git first:`n  $preview"
}
if (-not (Test-Path "docker-compose.prod.yml")) { throw "docker-compose.prod.yml is missing." }

if (-not $SkipTests) {
    Invoke-Checked "Frontend clean install" { Push-Location client; try { npm ci --no-audit --no-fund } finally { Pop-Location } }
    Invoke-Checked "Complete release gates" { & ".agents/skills/verify-erp-release/scripts/run_release_gates.ps1" }
}

$Archive = Join-Path $env:TEMP "mto360-$Sha.tar.gz"
Remove-Item -LiteralPath $Archive -Force -ErrorAction SilentlyContinue
Invoke-Checked "Create tracked-source archive" { git archive --format=tar.gz --output=$Archive HEAD }

$Target = "$SshUser@$VpsIp"
$SshOptions = @()
if ($SshKeyPath) {
    if (-not (Test-Path -LiteralPath $SshKeyPath)) { throw "SSH key not found: $SshKeyPath" }
    $SshOptions += @("-i", $SshKeyPath)
}

try {
    Invoke-Checked "Validate VPS prerequisites" {
        & ssh @SshOptions $Target "test -f /etc/mto360/.env && test `$(stat -c '%a' /etc/mto360/.env) -le 600 && test `$(df -Pk /opt | awk 'NR==2 {print `$4}') -gt 2097152"
    }
    Invoke-Checked "Upload release $Sha" {
        & scp @SshOptions $Archive "${Target}:/tmp/mto360-$Sha.tar.gz"
        & scp @SshOptions "scripts/vps/release.sh" "${Target}:/tmp/mto360-release.sh"
    }
    Invoke-Checked "Deploy and verify release $Sha" {
        & ssh @SshOptions $Target "chmod 700 /tmp/mto360-release.sh && /tmp/mto360-release.sh '$Sha' '/tmp/mto360-$Sha.tar.gz'"
    }
}
finally {
    Remove-Item -LiteralPath $Archive -Force -ErrorAction SilentlyContinue
}

Write-Host "Release $Sha is healthy. Previous release was preserved for rollback." -ForegroundColor Green
