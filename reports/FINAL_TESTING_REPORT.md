# Final Testing Report

**Tested against:** PostgreSQL 18.1 on Windows; Python 3.14.2  
**Database used for project tests:** `hospitality_demand`  
**Project schema:** `hospitality_analytics`  
**Existing sample schema:** `hospitality_demand.public`  
**Overall status:** PASS, with setup/test iterations disclosed below

## Test results

| Test | Result | Evidence |
|---|---|---|
| Python generator syntax and execution | PASS | Python generation command completed and wrote six expected CSVs. |
| Fixed-seed reproducibility | PASS | SHA-256 checksums of all six CSVs matched across two consecutive generator runs using the pinned environment. |
| Python cleaning | PASS | Cleaned copies generated with the same row counts; raw files retained. |
| Python data validation | PASS | All eight documented quality checks passed; see `reports/data_quality_report.json`. |
| PostgreSQL project schema | PASS | Six base tables in `hospitality_demand.hospitality_analytics`, six primary keys, and five foreign keys verified. |
| CSV import | PASS | PostgreSQL imported 8, 100, 500, 5,000, 15,000, and 36,500 rows respectively. |
| PostgreSQL data validation | PASS | Row counts, synthetic flags, revenue arithmetic, inventory sales reconciliation, and daily stock continuity passed; see `reports/results/database_validation.txt`. |
| Milestone 4 exploratory SQL | PASS | Four SQL files executed; outputs retained under `reports/results/`. |
| Six advanced analytical SQL queries | PASS | All six queries executed against PostgreSQL 18.1; CSV output saved for each. |
| Advanced results cross-validation | PASS | `scripts/validate_analysis_exports.py` passed all six analysis suites; see `reports/analysis_validation.json`. |
| Existing sample preservation | PASS | The six public tables and 18 rows were inspected read-only before and after project import. Project objects and DML were isolated to the new `hospitality_analytics` schema within the requested database. |
| Credential hygiene | PASS | Password used only in the command process environment; no credential stored in project files. |
| Streamlit offline dashboard | PASS | Fourteen Python/AppTest checks passed, including all ten pages and data/export reconciliation. |
| Live Streamlit PostgreSQL mode | NOT VERIFIED IN CURRENT RUN | The current environment has no configured PostgreSQL username/password variables. Prior database/view verification is documented, but no current app Live-mode query is claimed. |
| Local browser smoke test | PASS | App health endpoint returned `ok`; the server listened on `127.0.0.1:8501`; the rendered executive page displayed the custom navigation and synthetic KPIs/charts. |
| GitHub publication | NOT PERFORMED | No repository was initialized or published; owner approval is required. |

## Test iterations and failures

- The first analysis-export runner attempt inherited the Windows account
  name as the PostgreSQL role and failed authentication. No query ran
  successfully under that connection and no project database was modified.
  The runner was rerun with the configured PostgreSQL role supplied through
  the environment; all 12 schema/validation/query exports completed.
- After adding explicit search paths, the first CSV export contained psql's
  `SET` command tag before the header. The runner was changed to quiet mode,
  all outputs were regenerated, and the final exports passed validation.
- The first runs of the new export validator surfaced incorrect calls to a
  decimal parsing helper. Those test-code errors were corrected; the complete
  validator then passed all six analysis suites.
- An initial slow-mover rule based on activity months returned no candidates
  for this generated year. It was replaced with the documented
  category-relative bottom-quartile rule, the SQL was rerun, and the final
  output classifies 28 slow-moving candidates. There are no zero-sales
  products under the final non-moving definition.

## Repeatable commands

Run from the project root after setting PostgreSQL connection variables
without committing credentials:

```powershell
& .\.venv\Scripts\python.exe scripts\validate_data.py
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -X -v ON_ERROR_STOP=1 `
  -d hospitality_demand -f sql\validate_data.sql
& .\scripts\export_analysis_results.ps1
& .\.venv\Scripts\python.exe scripts\validate_analysis_exports.py
```

The import is not rerun by this test sequence because its target tables
already contain the validated dataset and the import script intentionally
refuses non-empty tables rather than truncating or replacing data.

## Streamlit dashboard validation (21 December 2026)

The dashboard tests were run using the existing Python 3.14.2 environment
with Streamlit 1.68.0, Plotly 6.9.0, SQLAlchemy 2.1.10, Psycopg 3.3.10,
Pandas 3.1.2, and pytest 9.2.0.

| Test | Result | Evidence |
|---|---|---|
| Unit, offline contract, and Streamlit AppTest suite | PASS | `python -m pytest tests -q` returned **15 passed**. |
| All ten pages | PASS | AppTest navigated through each page in Offline demonstration mode. |
| Actual offline quality and KPI reconciliation | PASS | All six table counts, synthetic labels, references, and sales/inventory checks passed against the checked-in files; totals matched saved PostgreSQL outputs. |
| Category-month and cohort outputs | PASS | Monthly measures reconcile to the 96-row saved SQL export; weighted age-one cohort retention is 200 / 494 = 40.4858%. |
| SQL Explorer boundary | PASS | All ten SQL files are allow-listed and `SELECT`/`WITH` only; arbitrary query IDs are rejected. Offline query result loading is tested. |
| Missing Live credentials | PASS | AppTest confirmed Live mode surfaces a configuration error and does not fall back to Offline mode. |
| Wrong database guard | PASS | Configuration test rejects `PGDATABASE=hospitality_analytics`; the app only permits `hospitality_demand`. |
| Python syntax/type diagnostics | PASS | `compileall` succeeded and Pylance workspace diagnostics returned no issues. |
| Local server / launcher | PASS | `run_dashboard.ps1` started the app; `/_stcore/health` returned `ok`; socket was bound to `127.0.0.1:8501`. |
| Live PostgreSQL connection from Streamlit | NOT VERIFIED | Current `PGUSER` and `PGPASSWORD` are absent. Do not treat earlier setup verification as an app connection test. |

No PostgreSQL writes were performed during dashboard development or testing.
The original `hospitality_demand.public` sample and 57,108 project-schema
records were not modified.
