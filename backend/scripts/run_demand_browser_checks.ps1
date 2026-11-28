$ErrorActionPreference = 'Stop'
$runnerPath = Join-Path $PSScriptRoot 'run_material_purchase_browser_checks.ps1'
$runner = [IO.File]::ReadAllText($runnerPath)
$runner = $runner.Replace('material_purchase_browser_fixture.py', 'demand_browser_fixture.py')
$runner = $runner.Replace('verify_material_purchase_browser.cjs', 'verify_demand_reconciliation.cjs')
$runner = $runner.Replace('reports/material-purchase-browser/', 'reports/demand-reconciliation/browser/')
$runner = $runner.Replace('$PSScriptRoot', ("'" + $PSScriptRoot.Replace("'", "''") + "'"))
& ([scriptblock]::Create($runner))
