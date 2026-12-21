# Power Query M scripts

## Connection parameters

In Power BI Desktop, create text parameters:

- `pServer`: PostgreSQL host and port, for example `localhost:5432`.
- `pDatabase`: `hospitality_demand`.

Use the PostgreSQL connector's **Import** mode for this dataset. When
prompted, authenticate through Power BI's PostgreSQL credential settings.
Do not put a password in an M query, a parameter, or a project file. Select
the `hospitality_demand` database and configure privacy/credential settings
for the approved server.

The following queries are separate Power Query queries. Name each query as
shown. The SQL references only the project schema and uses fully qualified
view names.

## `DimDate`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_dim_date",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `DimMonth`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_dim_month",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `DimCategory`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_dim_category",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `DimProduct`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_dim_product",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `DimCustomer`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_dim_customer",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `FactSalesLine`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_fact_sales_line",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `FactInventoryDaily`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_fact_inventory_daily",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## `FactCustomerCohortMonthly`

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_fact_customer_cohort_month",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## Role-playing month dimensions

Reference `DimMonth` twice in Power Query and rename the two references to
`DimCohortMonth` and `DimActivityMonth`. Keep both as separate model tables:
the cohort fact has independent `cohort_month` and `activity_month` roles.
Do not connect the daily `DimDate` to cohort activity, or a day-level date
range could imply partial monthly cohort observations.

## Optional monthly reconciliation query

The following query can be loaded temporarily to reconcile monthly
category totals with the sales fact. It is an aggregate of the same sale
lines; do not relate it to the sales fact or use it as an additional source
for revenue cards. Disable load after reconciliation, or leave it out of the
semantic model.

```powerquery
let
    Source = PostgreSQL.Database(pServer, pDatabase, [CreateNavigationProperties = false]),
    Result = Value.NativeQuery(
        Source,
        "SELECT * FROM hospitality_analytics.vw_dashboard_fact_category_monthly",
        null,
        [EnableFolding = true]
    )
in
    Result
```

## Type and model preparation

Keep PostgreSQL date/numeric/integer/boolean types when they are recognized.
Set `DimDate[date_key]` and the two month dimensions' `month_start` columns
to **Date** explicitly if connector inference differs. Mark `DimDate` as
the model's date table using `date_key`. Sort `DimDate[year_month]` by
`month_start` (or its numeric month key) and sort month names by
`month_number`.

No Power Query transformation is required for cleaning: SQL views expose
the validated keys, grains, completed-only sales measures, and fixed annual
classifications. Keep the synthetic-data label visible in report copy.

## Refresh and credentials

For Desktop refresh, use the PostgreSQL credential dialog and a least-
privilege role that has `USAGE` on `hospitality_analytics` and `SELECT` on
the dashboard views. Never embed credentials in the M source. A published
Power BI Service refresh would require an approved gateway/network setup
and explicit owner approval; it is not part of this deliverable.
