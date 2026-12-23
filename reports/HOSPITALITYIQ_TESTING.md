# HospitalityIQ verification · 23 December 2026

Windows · Python 3.14.2 · Node 22.17 · PostgreSQL 18.1 · local Chrome

## Automated checks

- Pytest passed 16 tests. FastAPI TestClient emitted a Starlette warning about future replacement of httpx. The API suite used both offline exports and the configured database, verified read-only mode, exercised six dashboard endpoints and all ten SQL entries, checked date filtering, invalid query rejection, download restrictions and Excel creation.
- All 25 validation checks passed per source. Expected table sizes matched actual counts. No data or schema was regenerated.
- Vitest and React Testing Library passed two tests covering money and absent values, sorting, debounced search and empty results. TypeScript and Vite production build succeeded. Vite ignored dependency-level use-client directives.
- Playwright with local Chrome rendered all ten pages. Checked the default revenue, Q1 filter and reset, source switch, live ABC query, CSV and Excel download events, dark theme and width at 390 px. No page exceptions were recorded. See screenshots/ for the captured screens. Desktop and mobile overview captures were also visually reviewed.
- Windows reserves 7972–8071, so the backend uses 8800. The launcher was rerun against existing IPv4 and IPv6 listeners and reused both services.

## Unfiltered reconciliation

| Measure | Verified annual value |
|---|---|
| Categories / products / customers | 8 / 100 / 500 |
| Orders / lines / inventory observations | 5,000 / 15,000 / 36,500 |
| Total source records | 57,108 |
| Completed / cancelled | 4,874 / 126 |
| Net revenue / completed units | $3,854,111.10 / 36,375 |
| Cancellation rate | 2.52% |
| Purchasers / repeat / repeat rate | 499 / 459 / 91.9840% |
| A / B / C / A share | 34 / 30 / 36 / 80.1690% |
| Slow / regular / non-moving | 28 / 72 / 0 |
| Stock-out product-days / frequency | 600 / 1.6438% |
| Zero closing / unmet units / fill rate | 35 / 1,551 / 95.9105% |
| Cohorts / weighted month one | 12 / 40.4858% |
| Category months | 96 |

Summing rounded per-product percentages initially yielded 80.1693%. Using $3,089,802.62 divided by full revenue before rounding restores agreement with SQL. Annual counts, rates and financial results matched the supplied benchmarks.

## Coverage boundaries

Browser automation sampled controls and screen sizes. It did not test every combined filter, print output, every chart export, every report, network failure or a clean-machine install. No independent human acceptance test or load test was performed. Native table heatmaps use hover values. Chart downloads contain SVG plots without surrounding HTML. The project has no existing PDF reports. Query 01 has a text export offline.
