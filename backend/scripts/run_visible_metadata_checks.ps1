$ErrorActionPreference = 'Stop'
$script = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'run_demand_reconciliation_checks.ps1'))
$script = $script.Replace('"test_demand_reconciliation"', '"test_visible_metadata"')
$script = $script.Replace('reports/demand-reconciliation/', 'reports/visible-metadata/')
$script = $script.Replace('$PSScriptRoot', ("'" + $PSScriptRoot.Replace("'", "''") + "'"))
& ([scriptblock]::Create($script))
