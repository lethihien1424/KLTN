$ErrorActionPreference = 'Stop'
$runner = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'run_material_purchase_browser_checks.ps1'))
$runner = $runner.Replace('material_purchase_browser_fixture.py', 'visible_metadata_browser_fixture.py')
$runner = $runner.Replace('verify_material_purchase_browser.cjs', 'verify_visible_metadata.cjs')
$runner = $runner.Replace('reports/material-purchase-browser/', 'reports/visible-metadata/browser/')
$runner = $runner.Replace('$PSScriptRoot', ("'" + $PSScriptRoot.Replace("'", "''") + "'"))
& ([scriptblock]::Create($runner))
