$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$files = @{}
foreach ($directory in @('backend/src', 'backend/tests')) {
    foreach ($file in Get-ChildItem -LiteralPath (Join-Path $projectRoot $directory) -Filter '*.py' -Recurse) {
        $relative = [IO.Path]::GetRelativePath($projectRoot, $file.FullName).Replace('\', '/')
        $files[$relative] = [IO.File]::ReadAllText($file.FullName)
    }
}
$runner = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'material_purchase_flow_test_runner.py'))
$payload = @{ files = $files; runner = $runner } | ConvertTo-Json -Depth 8 -Compress
$dockerExecutable = 'C:/Program Files/Docker/Docker/resources/bin/docker.exe'
$bootstrap = 'import json,sys; p=json.load(sys.stdin); scope={"__name__":"isolated_runner"}; exec(p["runner"],scope); sys.exit(scope["run"](p["files"]))'
$output = $payload | & $dockerExecutable exec -i milano_backend python -c $bootstrap 2>&1
$testExit = $LASTEXITCODE
$reportDirectory = Join-Path $projectRoot 'reports/material-purchase-flow'
New-Item -ItemType Directory -Path $reportDirectory -Force | Out-Null
$output | Set-Content -LiteralPath (Join-Path $reportDirectory 'backend-tests.txt') -Encoding utf8
$reportLine = $output | ForEach-Object { "$_" } | Where-Object { $_.StartsWith('{"tests":') } | Select-Object -Last 1
if ($reportLine) {
    $reportLine | Set-Content -LiteralPath (Join-Path $reportDirectory 'data-preservation.json') -Encoding utf8
}
$output | Where-Object { -not "$_".StartsWith('{"tests":') } | ForEach-Object { Write-Output "$_" }
if ($reportLine) {
    $report = $reportLine | ConvertFrom-Json
    $report | Select-Object tests,failures,errors,skipped,changed_public_objects,leftover_test_schemas | ConvertTo-Json -Compress
}
exit $testExit
