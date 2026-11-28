$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$files = @{}
foreach ($directory in @('backend/src', 'backend/verification')) {
    foreach ($file in Get-ChildItem -LiteralPath (Join-Path $projectRoot $directory) -Filter '*.py' -Recurse) {
        $relative = [IO.Path]::GetRelativePath($projectRoot, $file.FullName).Replace('\', '/')
        $relative = $relative.Replace('backend/verification/', 'backend/tests/')
        $files[$relative] = [IO.File]::ReadAllText($file.FullName)
    }
}
$runner = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'material_purchase_flow_test_runner.py')).Replace('"test_material_purchase_flow", "test_sales_delivery_date"', '"test_demand_reconciliation"')
$payload = @{ files = $files; runner = $runner } | ConvertTo-Json -Depth 8 -Compress
$bootstrap = 'import json,sys; p=json.load(sys.stdin); scope={"__name__":"isolated_runner"}; exec(p["runner"],scope); sys.exit(scope["run"](p["files"]))'
$output = $payload | & 'C:/Program Files/Docker/Docker/resources/bin/docker.exe' exec -i milano_backend python -c $bootstrap 2>&1
$testExit = $LASTEXITCODE
$output | Set-Content -LiteralPath (Join-Path $projectRoot 'reports/demand-reconciliation/backend-tests.txt') -Encoding utf8
$output | Where-Object { -not "$_".StartsWith('{"tests":') } | ForEach-Object { Write-Output "$_" }
$reportLine = $output | Where-Object { "$_".StartsWith('{"tests":') } | Select-Object -Last 1
if ($reportLine) {
    $reportLine | Set-Content -LiteralPath (Join-Path $projectRoot 'reports/demand-reconciliation/data-preservation.json') -Encoding utf8
    $reportLine | ConvertFrom-Json | Select-Object tests,failures,errors,changed_public_objects,leftover_test_schemas | ConvertTo-Json -Compress
}
exit $testExit
