param(
    [Parameter(Mandatory=$true)][string]$DumpFile,
    [Parameter(Mandatory=$true)][string]$Baseline,
    [Parameter(Mandatory=$true)][string]$ExpectedSha256,
    [string]$SecretFile = 'deployment/neon.local.env'
)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
$dumpPath = (Resolve-Path -LiteralPath $DumpFile).Path
$baselinePath = (Resolve-Path -LiteralPath $Baseline).Path
$secretPath = (Resolve-Path -LiteralPath $SecretFile).Path
$baselineData = Get-Content -LiteralPath $baselinePath -Raw | ConvertFrom-Json
if ($ExpectedSha256 -notmatch '^[0-9a-fA-F]{64}$' -or (Get-FileHash -Algorithm SHA256 -LiteralPath $dumpPath).Hash -ne $ExpectedSha256) { throw 'Backup checksum mismatch; refusing restore.' }
$pgRestore = (Get-Command pg_restore.exe -ErrorAction Stop).Source
$docker = (Get-Command docker.exe -ErrorAction Stop).Source
$reportDir = Join-Path $PSScriptRoot 'reports'
New-Item -ItemType Directory -Force $reportDir | Out-Null
$urlLines = @(Get-Content -LiteralPath $secretPath | Where-Object { $_ -match '^DATABASE_URL=' })
if ($urlLines.Count -ne 1) { throw 'Secret file must contain exactly one DATABASE_URL.' }
$rawUrl = $urlLines[0].Substring('DATABASE_URL='.Length).Trim().Trim('"').Trim("'")
try { $uri = [Uri]$rawUrl } catch { throw 'Cannot parse Neon connection string; value suppressed.' }
if ($uri.Scheme -notin @('postgres','postgresql','postgresql+psycopg2','postgresql+psycopg')) { throw 'Unsupported database scheme.' }
if ($uri.Host -notmatch '\.neon\.(tech|build)$' -or $uri.Host -match '-pooler\.') { throw 'Use a direct Neon endpoint.' }
$query = @{}
foreach ($pair in $uri.Query.TrimStart('?').Split('&')) {
    if (-not $pair) { continue }
    $parts = $pair.Split('=',2)
    $query[[Uri]::UnescapeDataString($parts[0])] = [Uri]::UnescapeDataString($parts[1])
}
if ($query['sslmode'] -notin @('require','verify-ca','verify-full')) { throw 'SSL is required.' }
foreach ($key in $query.Keys) {
    if ($key -notin @('sslmode','channel_binding','connect_timeout')) { throw 'Review unsupported connection option before restoring.' }
}
$userParts = $uri.UserInfo.Split(':',2)
if ($userParts.Count -ne 2) { throw 'Connection string must include user and password.' }
$envNames = @('PGHOST','PGPORT','PGDATABASE','PGUSER','PGPASSWORD','PGSSLMODE','PGCHANNELBINDING','PGCONNECT_TIMEOUT')
$previous = @{}
foreach ($name in $envNames) { $previous[$name] = [Environment]::GetEnvironmentVariable($name,'Process') }
try {
    [Environment]::SetEnvironmentVariable('PGHOST',$uri.Host,'Process')
    [Environment]::SetEnvironmentVariable('PGPORT',$(if ($uri.Port -gt 0) { [string]$uri.Port } else { '5432' }),'Process')
    [Environment]::SetEnvironmentVariable('PGDATABASE',[Uri]::UnescapeDataString($uri.AbsolutePath.TrimStart('/')),'Process')
    [Environment]::SetEnvironmentVariable('PGUSER',[Uri]::UnescapeDataString($userParts[0]),'Process')
    [Environment]::SetEnvironmentVariable('PGPASSWORD',[Uri]::UnescapeDataString($userParts[1]),'Process')
    [Environment]::SetEnvironmentVariable('PGSSLMODE',$query['sslmode'],'Process')
    [Environment]::SetEnvironmentVariable('PGCHANNELBINDING',$(if ($query['channel_binding']) { $query['channel_binding'] } else { 'prefer' }),'Process')
    [Environment]::SetEnvironmentVariable('PGCONNECT_TIMEOUT','20','Process')
    & $docker cp (Join-Path $PSScriptRoot 'audit_database.py') milano_backend:/tmp/milano_audit_database.py
    if ($LASTEXITCODE -ne 0) { throw 'Cannot copy audit script.' }
    & $docker exec --env-file $secretPath -e PYTHONPATH=/app -w /app milano_backend python /tmp/milano_audit_database.py --neon --output /tmp/neon-preflight.json
    if ($LASTEXITCODE -ne 0) { throw 'Neon preflight failed.' }
    & $docker cp milano_backend:/tmp/neon-preflight.json (Join-Path $reportDir 'neon-preflight.json')
    if ($LASTEXITCODE -ne 0) { throw 'Cannot save preflight.' }
    $pre = Get-Content -LiteralPath (Join-Path $reportDir 'neon-preflight.json') -Raw | ConvertFrom-Json
    if (@($pre.tables.PSObject.Properties).Count -ne 0 -or @($pre.sequences.PSObject.Properties).Count -ne 0 -or @($pre.schema.functions).Count -ne 0) { throw 'Target is not empty; refusing restore.' }
    if (-not $pre.ssl -or -not $pre.can_create_in_public) { throw 'SSL or CREATE privilege preflight failed.' }
    if ([int][math]::Floor($pre.server_version_num / 10000) -lt [int][math]::Floor($baselineData.server_version_num / 10000)) { throw 'Target major PostgreSQL version is older than source.' }
    # pgcrypto is present in the source and supported on Neon. Verify both
    # availability and trusted installation permissions before restoring it.
    foreach ($extension in $baselineData.extensions) {
        $extensionName = $extension[0]
        if ($extensionName -notin @('plpgsql','pgcrypto')) { throw 'Source has an extension requiring Neon compatibility review.' }
        $available = @($pre.reviewed_available_extensions | Where-Object name -eq $extensionName)
        if ($available.Count -ne 1) { throw 'Source extension is unavailable on the target.' }
        if (-not $available[0].installed -and (-not $available[0].trusted -or -not $pre.can_create_in_database)) { throw 'Target cannot install the required trusted extension.' }
    }
    $restoreVersion = & $pgRestore --version
    if ($restoreVersion -notmatch '(\d+)\.\d+' -or [int]$Matches[1] -lt [int][math]::Floor($baselineData.server_version_num / 10000)) { throw 'pg_restore must be at least the source PostgreSQL major version.' }
    $restoreOutput = & $pgRestore -w --dbname $env:PGDATABASE --no-owner --no-privileges --exit-on-error --single-transaction $dumpPath 2>&1
    if ($LASTEXITCODE -ne 0) {
        $privateError = ($restoreOutput | Out-String) -replace '(?i)postgres(?:ql)?(?:\+[a-z0-9]+)?://[^\s]+','[connection string omitted]'
        [System.IO.File]::WriteAllText((Join-Path $reportDir 'neon-restore-error.private.log'),$privateError)
        throw 'pg_restore failed and transaction rolled back; diagnostics saved privately.'
    }
    & $docker cp $baselinePath milano_backend:/tmp/neon-source-baseline.json
    if ($LASTEXITCODE -ne 0) { throw 'Cannot copy baseline.' }
    & $docker exec --env-file $secretPath -e PYTHONPATH=/app -w /app milano_backend python /tmp/milano_audit_database.py --neon --output /tmp/neon-restored.json --compare /tmp/neon-source-baseline.json
    $auditExit = $LASTEXITCODE
    & $docker cp milano_backend:/tmp/neon-restored.json (Join-Path $reportDir 'neon-restored.json')
    if ($auditExit -ne 0) { throw 'Restored database comparison failed; inspect the report before deployment.' }
    $restored = Get-Content -LiteralPath (Join-Path $reportDir 'neon-restored.json') -Raw | ConvertFrom-Json
    $hasPrice = @($restored.schema.columns | Where-Object { $_[0] -eq 'lich_su_tieu_thu' -and $_[1] -eq 'don_gia' }).Count -gt 0
    if (-not $hasPrice) {
        $psql = (Get-Command psql.exe -ErrorAction Stop).Source
        $migrationFile = Join-Path $repoRoot 'database/migrations/20261205_sales_unit_price.sql'
        $migrationOutput = & $psql -X -w -q -v ON_ERROR_STOP=1 -f $migrationFile 2>&1
        if ($LASTEXITCODE -ne 0) { throw 'Sales unit-price migration failed; details suppressed.' }
        & $docker exec --env-file $secretPath -e PYTHONPATH=/app -w /app milano_backend python /tmp/milano_audit_database.py --neon --output /tmp/neon-ready.json
        if ($LASTEXITCODE -ne 0) { throw 'Post-migration audit failed.' }
        & $docker cp milano_backend:/tmp/neon-ready.json (Join-Path $reportDir 'neon-ready.json')
        if ($LASTEXITCODE -ne 0) { throw 'Cannot save post-migration audit.' }
        $ready = Get-Content -LiteralPath (Join-Path $reportDir 'neon-ready.json') -Raw | ConvertFrom-Json
        foreach ($table in $restored.tables.PSObject.Properties) {
            if ($table.Name -eq 'schema_migrations') { continue }
            if ($ready.tables.($table.Name) -ne $table.Value) { throw 'Business row count changed during migration.' }
        }
        if ($ready.migrations -notcontains '20261205_sales_unit_price' -or $ready.tables.schema_migrations -ne ($restored.tables.schema_migrations + 1)) { throw 'Migration ledger check failed.' }
        $migrationOutput = $null
    }
    [pscustomobject]@{ restored=$true; sha256=(Get-FileHash -Algorithm SHA256 -LiteralPath $dumpPath).Hash; report='deployment/reports/neon-restored.json' } | ConvertTo-Json
} finally {
    foreach ($name in $envNames) { [Environment]::SetEnvironmentVariable($name,$previous[$name],'Process') }
    $rawUrl = $null
    $restoreOutput = $null
}
