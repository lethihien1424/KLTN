$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$client = [IO.File]::ReadAllText((Join-Path $projectRoot 'backend/verification/asgi_client.py'))
$probe = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'probe_visible_metadata_api.py')).Replace('from asgi_client import ASGIClient', '# ASGI helper injected by runner')
$source = $client + "`n" + $probe
$output = $source | & 'C:/Program Files/Docker/Docker/resources/bin/docker.exe' exec -i milano_backend python -
if ($LASTEXITCODE) { throw 'Read-only API probe failed' }
$output | Set-Content -LiteralPath (Join-Path $projectRoot 'reports/visible-metadata/api-checks.json') -Encoding utf8
$report = $output | ConvertFrom-Json
$report | Select-Object passed,read_only
$report.routes | Group-Object status | Select-Object Name,Count
$report.leaks | ConvertTo-Json -Depth 5
$report.exports | Select-Object path,status,cells,leaks | Format-Table
