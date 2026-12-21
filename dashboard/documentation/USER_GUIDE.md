# HospitalityIQ Streamlit dashboard user guide

## Start the application

From the project root in PowerShell:

1. Create the local Python environment if it does not already exist:

   ```powershell
   py -3.14 -m venv .venv
   & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Start the dashboard:

   ```powershell
   .\run_dashboard.ps1
   ```

3. Open `http://localhost:8501`.

Offline demonstration is selected by default and requires no database
credentials. To stop the local server, press `Ctrl+C` in the same terminal.

## Choose a source

The **Data source** control is in the sidebar:

- **Offline demonstration** uses local synthetic input CSVs and saved
  PostgreSQL result exports. It performs no database access and does not
  execute SQL.
- **Live PostgreSQL** uses read-only views in
  `hospitality_demand.hospitality_analytics`. Set the five PostgreSQL
  connection variables in the process environment or ignored `.env` file
  before selecting it.

The selected mode is explicit. Connection failure in Live mode is displayed
as an error and does not change the mode.

## Navigate the ten pages

Use the **Navigate** sidebar control:

1. **Executive Overview** — selected-period revenue, orders, average order
   value, cancellations, repeat purchasing, completed units, inventory
   service, monthly trend, and category contribution.
2. **ABC Classification** — annual product-revenue ranks, cumulative share,
   class contributions, and product detail.
3. **Product Movement** — category-relative bottom-quartile movers,
   regular movers, and zero-sale items.
4. **Inventory Intelligence** — stock-out event frequency, zero closing
   stock, unmet demand, fill rate, and product-level risk.
5. **Demand Trends** — category-level monthly completed units/revenue and
   month-over-month changes.
6. **Customer Cohorts** — first-observed purchase-month cohorts, customer
   activity by cohort age, and eligibility-weighted retention.
7. **Data Quality** — run and export row-count, key, reference, synthetic
   label, date coverage, cancelled-revenue, and sales/inventory checks.
8. **SQL Explorer** — read the SQL and view outputs for the ten approved
   analyses. Live mode executes these approved scripts read-only; Offline
   mode reads their saved outputs.
9. **Reports & Downloads** — project documentation, synthetic CSVs, SQL
   scripts, and result exports.
10. **About & Data Guide** — rendered ER graph, metric definitions, source
    details, and known limitations.

## Use filters

Relevant filters appear in the sidebar on the overview, inventory, and
demand pages; category/product filters are also available on the ABC and
movement pages. Filter choices persist across navigation. **Reset filters**
clears the saved selections.

The cancellation-rate denominator includes both completed and cancelled
orders regardless of the visible status selection. Inventory measures are
filtered by product/date, not order status. ABC and movement classes are
fixed full-year labels. Customer cohort analysis is not subject to daily
date filters because doing so would change cohort eligibility and the fixed
retention denominators.

Monthly values use the exact selected date range. If a month is only partly
included, its displayed total is partial and its month-over-month percentage
is omitted. Growth is also omitted when the prior month is incomplete or
has a zero baseline.

## Export

Use a page's download controls to export filtered tables and summaries as
CSV or Excel. SQL Explorer lets you export each query result set. The
Reports & Downloads page provides the saved original SQL outputs and
project deliverables.

All exported records are synthetic. Saved result files are actual prior
PostgreSQL outputs; the app does not claim that offline results are a new
database execution.

## Troubleshooting

- **PostgreSQL connection error:** check that PostgreSQL is running and that
  `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and
  `PGDATABASE=hospitality_demand` are set correctly.
- **Wrong database rejected:** use `hospitality_demand`; the separate
  `hospitality_analytics` database is not the project target.
- **Required view missing:** the existing `vw_dashboard_*` views must be
  present in schema `hospitality_analytics`. The app intentionally does not
  create or replace database objects.
- **Offline file missing:** confirm that `data/raw/` and
  `reports/results/` contain the checked-in synthetic inputs and result
  exports.
- **Port already in use:** stop the other local service using port 8501
  before launching the dashboard.

The local server binds to `127.0.0.1`; it is not intentionally exposed to
other devices on the network. Do not share `.env` contents, commit
credentials, or publish the project without owner approval.
