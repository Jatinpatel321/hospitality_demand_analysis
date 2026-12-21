# Streamlit dashboard architecture

## Application boundary

The dashboard is a local, Python-only Streamlit application. It runs in the
existing workspace and has no separate web service, frontend build, API, or
deployment configuration. The active entry point is `dashboard/app.py`.

All data and findings are synthetic. The application connects only to the
already existing PostgreSQL database `hospitality_demand` and schema
`hospitality_analytics`; it never targets the separate legacy database named
`hospitality_analytics`.

## Components

| Component | Responsibility |
|---|---|
| `config.py` | Workspace paths, source-mode labels, environment-variable parsing, and database-target guard. |
| `database.py` | SQLAlchemy/Psycopg engine and short, read-only PostgreSQL transactions. |
| `data_service.py` | Allow-listed live-view access, cached CSV reads, and offline fact/dimension assembly. |
| `context.py` | Page-scoped lazy dataset access and source-mode context. |
| `filters.py` | Shared filter widgets, saved filter state, and page applicability. |
| `analytics.py` | Pure DataFrame filters, KPI calculations, monthly aggregation, and business signals. |
| `data_quality.py` | Source-independent checks for expected grain, keys, references, labels, dates, and reconciliation. |
| `query_catalog.py` | Ten approved SQL IDs, SQL source validation, saved offline result mapping, and live execution. |
| `ui.py` | Shared metrics, tables, Plotly styling, CSV/Excel exports, and source labels. |
| `app_pages/` | Ten independently rendered page modules; avoids Streamlit's legacy `pages/` auto-discovery. |
| `dashboard/sql/` | Existing PostgreSQL views and read-only reconciliation SQL. |

## Explicit data-source modes

### Offline demonstration

Offline mode is selected by default. It reads:

- The six synthetic input CSVs in `data/raw/`.
- The saved actual output files in `reports/results/`.
- No network or database connection is attempted.
- SQL Explorer displays saved PostgreSQL output and clearly states that it
  did not execute SQL.

Products and customers are assembled from raw input files and the previously
verified ABC, movement, and completed-order aggregates. Sales lines are
assembled by a validated many-to-one merge between order details and orders.
Cancelled lines have zero completed units and revenue.

### Live PostgreSQL

Live mode requires `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, and
`PGDATABASE=hospitality_demand`. Credentials are read from the process
environment or an ignored `.env` file. No credential appears in application
logs, SQL parameters, exports, or UI text.

At startup the application checks the database name, PostgreSQL version,
project schema existence, and schema usage permission. It reads only the
seven registered `vw_dashboard_*` views. A failed connection or missing
view is shown as an error; the application does not fall back to offline
data.

The SQLAlchemy helper begins a transaction, marks it read-only, sets a
controlled search path, executes the requested view/query, then rolls back
the transaction. Engine connection parameters are hidden in SQLAlchemy
logging.

## SQL Explorer safety

The explorer does not expose a SQL editor or accept arbitrary SQL. Its
selection maps to one of the ten fixed scripts under `sql/analysis/`.
Before execution, the script parser removes the standard `SET search_path`
statement and requires every remaining statement to begin with `SELECT` or
`WITH`. The database helper independently enforces a read-only transaction.
Unknown query IDs are rejected.

## Filter and calculation semantics

- Date, month, quarter, category, product, movement, ABC, and order-status
  filters are applied only on the pages where they are relevant.
- Filter values are retained when navigation moves between pages.
- The cancellation rate uses completed plus cancelled orders, even if a
  user filters the displayed sales to one status.
- Repeat-purchase rate uses customers with at least one completed order in
  the current product/date selection as its denominator.
- ABC and movement labels remain fixed to the verified full-year analysis;
  dashboard selections do not silently reclassify products.
- Cohort rates use the original cohort size; age-level weighted rates use
  the saved eligible-customer denominator. Missing future cohort ages are
  not treated as zero retention.
- Monthly values obey exact date filters. Month-over-month growth is
  suppressed if the current or previous month is incomplete, if the
  preceding value is zero, or if there is no preceding month.
- Inventory stock-out event flags and end-of-day zero closing stock remain
  separate measures. Order status does not alter inventory metrics.

## Cache and privacy

PostgreSQL connections use a small SQLAlchemy pool with connection
pre-pinging. Live view frames and local CSV reads use Streamlit's in-memory
resource/data caches with a five-minute data TTL. The app does not cache
credentials in files or persistent storage.

`data/raw/` is retained as a project deliverable. Only `.env`, Streamlit
secrets, the local virtual environment, cleaned generated copies, and test
caches are ignored by Git.
