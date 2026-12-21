# Dashboard architecture

## Scope and source

HospitalityIQ is a Power BI semantic-model/report extension for Demand
Queries – Hospitality. The sole dashboard data source is the synthetic
2025 project dataset in PostgreSQL database `hospitality_demand`, schema
`hospitality_analytics`. The original sample tables in `public` are not
queried by dashboard views and remain outside the project extension.

## Data flow

```text
hospitality_analytics source tables
              |
              +--> additive vw_dashboard_* SQL views
                        |
                        +--> Power Query PostgreSQL connector (Import)
                                  |
                                  +--> Power BI star/role-playing model
                                            |
                                            +--> DAX measures
                                                      |
                                                      +--> six visible report pages
```

The source tables stay at their existing grain. Views provide one row per
dimension member, sales line, inventory product-day, category-month, or
observable cohort/activity-month. `FactSalesLine` and
`FactInventoryDaily` remain separate facts; revenue is never aggregated
after joining the facts together. `FactCategoryMonthly` is a validation
aggregate and is not required in the report model.

## SQL changes and safety

`sql/dashboard_views.sql` creates or replaces nine named views in the
already-existing `hospitality_analytics` schema. The views contain only
`SELECT` logic over that project schema. No database is created or dropped;
source tables are not altered; source records are not inserted, replaced, or
deleted. The SQL script is transactional.

`sql/dashboard_validation.sql` runs in a read-only transaction and raises
an error if row counts, fact grains, SQL classifications, or benchmark
reconciliations differ. Its actual output is recorded in
`exports/dashboard_validation_output.txt`.

## Semantic model

The intended star/role-playing design and each relationship are documented
in [`DATA_MODEL.md`](DATA_MODEL.md). All relationships are one-to-many and
single-direction. Date/product/category/customer dimensions filter their
respective facts; role-playing month dimensions filter cohort rows. No
fact-to-fact relationship or ambiguous cohort date path is used.

## Security and operations

Power BI credentials belong in Power BI's secure PostgreSQL credential
settings, not in M queries or repository files. A dedicated PostgreSQL role
with schema `USAGE` and view `SELECT` is recommended. Power BI Service,
gateway deployment, and GitHub publication are not authorized or included.

All dataset records and resulting insights are synthetic. They demonstrate
analytical techniques and are not hotel operating facts or forecasts.
