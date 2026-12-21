param(
    [string]$PsqlPath = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$resultDirectory = Join-Path $root "reports\results"

if (-not (Test-Path -LiteralPath $PsqlPath)) {
    throw "psql was not found at '$PsqlPath'. Supply its installed path with -PsqlPath."
}
if ($env:PGDATABASE -and $env:PGDATABASE -ne "hospitality_demand") {
    throw "PGDATABASE must be hospitality_demand; refusing to run against another database."
}

New-Item -ItemType Directory -Force -Path $resultDirectory | Out-Null
$exports = @(
    @{ Sql = "sql\verify_schema.sql"; Output = "project_schema_verification.txt"; Csv = $false },
    @{ Sql = "sql\validate_data.sql"; Output = "database_validation.txt"; Csv = $false },
    @{ Sql = "sql\analysis\01_dataset_profile.sql"; Output = "01_dataset_profile.txt"; Csv = $false },
    @{ Sql = "sql\analysis\02_monthly_order_volume.sql"; Output = "02_monthly_order_volume.csv"; Csv = $true },
    @{ Sql = "sql\analysis\03_category_catalog_baseline.sql"; Output = "03_category_catalog_baseline.csv"; Csv = $true },
    @{ Sql = "sql\analysis\04_channel_status_baseline.sql"; Output = "04_channel_status_baseline.csv"; Csv = $true },
    @{ Sql = "sql\analysis\05_abc_classification.sql"; Output = "05_abc_classification.csv"; Csv = $true },
    @{ Sql = "sql\analysis\06_slow_moving_products.sql"; Output = "06_slow_moving_products.csv"; Csv = $true },
    @{ Sql = "sql\analysis\07_stockout_inventory_performance.sql"; Output = "07_stockout_inventory_performance.csv"; Csv = $true },
    @{ Sql = "sql\analysis\08_category_monthly_demand.sql"; Output = "08_category_monthly_demand.csv"; Csv = $true },
    @{ Sql = "sql\analysis\09_customer_cohort_retention.sql"; Output = "09_customer_cohort_retention.csv"; Csv = $true },
    @{ Sql = "sql\analysis\10_business_kpis.sql"; Output = "10_business_kpis.csv"; Csv = $true }
)

Push-Location $root
try {
    foreach ($export in $exports) {
        $sqlPath = Join-Path $root $export.Sql
        $outputPath = Join-Path $resultDirectory $export.Output
        $arguments = @(
            "-X",
            "-q",
            "-w",
            "-v", "ON_ERROR_STOP=1",
            "-d", "hospitality_demand",
            "-f", $sqlPath,
            "-o", $outputPath
        )
        if ($export.Csv) {
            $arguments = @(
                "-X",
                "--csv",
                "-q",
                "-w",
                "-v", "ON_ERROR_STOP=1",
                "-d", "hospitality_demand",
                "-f", $sqlPath,
                "-o", $outputPath
            )
        }
        & $PsqlPath @arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Query export failed for '$($export.Sql)' with psql exit code $LASTEXITCODE."
        }
        Write-Output "Exported $($export.Output)"
    }
}
finally {
    Pop-Location
}
