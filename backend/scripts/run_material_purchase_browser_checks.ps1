$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$dockerExe = 'C:/Program Files/Docker/Docker/resources/bin/docker.exe'
$runId = (Get-Date -Format 'yyyyMMdd_HHmmss')
$database = "milano_flow_browser_test_$runId"
$container = "milano_flow_browser_test_$runId"
if ($database -notmatch '^milano_flow_browser_test_[0-9]{8}_[0-9]{6}$') { throw 'Unexpected disposable database name' }
$outputDirectory = Join-Path $projectRoot "reports/material-purchase-browser/$runId"
New-Item -ItemType Directory -Path $outputDirectory -Force | Out-Null
$snapshotCode = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'material_purchase_flow_test_runner.py'))
$snapshotCode += "`nfrom src.core.database import engine`nprint(json.dumps(snapshot(engine)))"
$snapshotCode = $snapshotCode.Replace('if __name__ == "__main__":', 'if False:')
function SourceSnapshot {
    $result = $snapshotCode | & $dockerExe exec -i milano_backend python -
    if ($LASTEXITCODE) { throw 'Source snapshot failed' }
    return ($result | ConvertFrom-Json -AsHashtable)
}
$before = SourceSnapshot
$before | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outputDirectory 'source-before.json') -Encoding utf8
$dbCreated = $false
$containerCreated = $false
$passed = $false
try {
    # Copy the actual schema, including ID/stock triggers and constraints, with
    # zero source rows. All following writes target the disposable database.
    $create = 'set -eu; export PGPASSWORD="$POSTGRES_PASSWORD"; createdb -U "$POSTGRES_USER" "$1"'
    & $dockerExe exec milano_postgres sh -c $create create $database
    if ($LASTEXITCODE) { throw 'Test database creation failed' }
    $dbCreated = $true
    $clone = 'set -eu; export PGPASSWORD="$POSTGRES_PASSWORD"; pg_dump --schema-only --no-owner --no-privileges -U "$POSTGRES_USER" -d "$POSTGRES_DB" | psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1" >/dev/null'
    & $dockerExe exec milano_postgres sh -c $clone clone $database
    if ($LASTEXITCODE) { throw 'Test schema copy failed' }
    $image = & $dockerExe inspect milano_backend --format '{{.Config.Image}}'
    $networkInfo = & $dockerExe inspect milano_backend --format '{{json .NetworkSettings.Networks}}' | ConvertFrom-Json -AsHashtable
    $network = @($networkInfo.Keys)[0]
    $backendPath = Join-Path $projectRoot 'backend'
    $start = 'python /workspace/scripts/material_purchase_browser_fixture.py seed > /tmp/flow-session.json && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --lifespan off'
    $null = & $dockerExe run -d --name $container --label "milano.flow-browser-test=$runId" --network $network --env-file (Join-Path $backendPath '.env') `
        -e "DATABASE_URL=" -e "DB_HOST=milano_postgres" -e "DB_NAME=$database" `
        -e 'CORS_ORIGINS=http://127.0.0.1:5176' -p '127.0.0.1::8000' `
        -v "${backendPath}:/workspace:ro" -v "${backendPath}/src:/app/src:ro" --entrypoint sh $image -c $start
    $launchExit = $LASTEXITCODE
    $ownerLabel = & $dockerExe inspect $container --format '{{ index .Config.Labels "milano.flow-browser-test" }}'
    $containerCreated = ($LASTEXITCODE -eq 0 -and $ownerLabel -eq $runId)
    if ($launchExit -or -not $containerCreated) { throw 'Isolated API launch failed' }
    $published = & $dockerExe port $container 8000/tcp
    $apiOrigin = 'http://' + $published.Trim()
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if ($attempt % 5 -eq 0) {
            $running = & $dockerExe inspect $container --format '{{.State.Running}}'
            if ($running -ne 'true') { throw 'Test API stopped; inspect api.log' }
        }
        try {
            $health = Invoke-RestMethod -Uri "$apiOrigin/api/health" -TimeoutSec 2
            if ($health.status -eq 'healthy') { $ready = $true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw 'Isolated API did not become healthy' }
    $session = & $dockerExe exec $container cat /tmp/flow-session.json | ConvertFrom-Json
    if ($session.database -ne $database) { throw 'Wrong database in test session' }
    $env:MILANO_FLOW_TOKEN = $session.access_token
    $env:MILANO_FLOW_OUTPUT = $outputDirectory
    $env:MILANO_FLOW_TODAY = $session.today
    $env:MILANO_FLOW_API = $apiOrigin
    & node (Join-Path $PSScriptRoot 'verify_material_purchase_browser.cjs')
    if ($LASTEXITCODE) { throw 'Browser verification failed' }
    $verification = & $dockerExe exec $container python /workspace/scripts/material_purchase_browser_fixture.py verify
    if ($LASTEXITCODE) { throw 'Test DB reconciliation failed' }
    $verification | Set-Content -LiteralPath (Join-Path $outputDirectory 'database-verification.json') -Encoding utf8
    $passed = $true
} finally {
    Remove-Item Env:MILANO_FLOW_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:MILANO_FLOW_OUTPUT -ErrorAction SilentlyContinue
    Remove-Item Env:MILANO_FLOW_TODAY -ErrorAction SilentlyContinue
    Remove-Item Env:MILANO_FLOW_API -ErrorAction SilentlyContinue
    if ($containerCreated) {
        & $dockerExe logs $container 2>&1 | Set-Content -LiteralPath (Join-Path $outputDirectory 'api.log') -Encoding utf8
        $null = & $dockerExe rm -f $container
        if ($LASTEXITCODE) { throw 'Test API cleanup failed' }
    }
    if ($dbCreated) {
        $drop = 'set -eu; export PGPASSWORD="$POSTGRES_PASSWORD"; dropdb --force -U "$POSTGRES_USER" "$1"'
        & $dockerExe exec milano_postgres sh -c $drop cleanup $database
        if ($LASTEXITCODE) { throw 'Test database cleanup failed' }
    }
    $after = SourceSnapshot
    $after | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $outputDirectory 'source-after.json') -Encoding utf8
    $changed = @(@($before.Keys) + @($after.Keys) | Sort-Object -Unique | Where-Object {
        (ConvertTo-Json -InputObject $before[$_] -Compress) -ne (ConvertTo-Json -InputObject $after[$_] -Compress)
    })
    $record = @{ passed = $passed; changed_source_objects = $changed; test_database_removed = $dbCreated;
        test_container_removed = $containerCreated; database = $database; output = $outputDirectory }
    $record | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $outputDirectory 'result.json') -Encoding utf8
    $record | ConvertTo-Json -Depth 6
    if ($changed.Count) { throw 'Source database changed during verification; inspect preservation report' }
}
