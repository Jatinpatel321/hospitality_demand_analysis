# Streamlit dashboard testing report

**Application:** HospitalityIQ Streamlit dashboard  
**Data source under test:** Offline demonstration (saved synthetic CSVs and
verified PostgreSQL outputs)  
**Runtime:** Python 3.14.2; Streamlit 1.68.0; Pandas 3.1.2; Plotly 6.9.0  
**Status:** Offline dashboard validation complete (15 tests passed); browser
smoke test passed. Live application connection verification is recorded
separately below.

## Tests

| Test area | Result | Evidence |
|---|---|---|
| Analytics filters and KPI denominators | PASS | Focused tests cover empty status selections, cancellation denominator, repeat purchasers, average order value, inventory event denominator, and fill rate. |
| Monthly demand date range | PASS | Tests cover exact partial-month totals, suppression of partial-month growth, complete adjacent-month growth, and zero prior-period values. |
| Cohort retention mapping | PASS | Percentage exports are normalized to fractions and the age-one weighted denominator remains 200 / 494 = 40.4858%. |
| Approved SQL catalog | PASS | All ten registered query scripts are checked as `SELECT`/`WITH` only; arbitrary query IDs are rejected. |
| Data quality logic | PASS | Unit test exercises expected counts for all six tables, synthetic labels, references, and unit-reconciliation checks. |
| Actual offline dataset contract | PASS | Six table counts, all synthetic labels, references, date coverage, sales-to-inventory units, KPI totals, cohort denominator, and category-month exports were reconciled using the actual project files. |
| Streamlit AppTest navigation | PASS | The offline app rendered all ten pages without an AppTest exception. |
| Local HTTP/browser smoke test | PASS | `run_dashboard.ps1` started the app, the health endpoint returned `ok`, the application listened on `127.0.0.1:8501`, and the custom sidebar and executive dashboard rendered in the browser. |
| Live PostgreSQL mode | NOT YET VERIFIED FOR THIS DASHBOARD RUN | The pre-existing database/schema/views were verified in the project history. A new dashboard-mode connection is not claimed unless the current environment has usable local credentials and the test is run. |
| Browser rendering | NOT YET VERIFIED | AppTest verifies Streamlit page execution but does not replace a real browser visual review. |

## Important implementation checks

- Offline mode never invokes the PostgreSQL helper.
- Live connection errors do not fall back to saved exports.
- Query Explorer accepts only a fixed query ID and executes under a
  read-only transaction.
- Revenue is never joined to inventory facts for KPI aggregation.
- Cohort age-level weighted numerator and denominator values repeat across
  cohort rows; the UI reads one value per age rather than summing repeated
  window results.
- Monthly revenue matches the saved PostgreSQL output to floating-point
  precision; monthly growth is compared against the rounded SQL export within
  its four-decimal output precision.
- The original `hospitality_demand.public` sample and the 57,108 project
  table rows were not changed while building or testing the Streamlit app.

## Reproduce the current suite

From the project root:

```powershell
& .\.venv\Scripts\python.exe -m pytest tests -q
```

The suite returned **15 passed** on 21 December 2026. Do not mark the app's
Live mode tested based only on the earlier database setup verification.
