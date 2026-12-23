from datetime import date, datetime, timezone
from typing import Literal
import logging, time, json, io
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from .config import PROJECT_ROOT as root, LIVE_MODE, OFFLINE_MODE
from .context import DashboardContext
from .filters import DashboardFilters
from .database import connection_status, read_only_dataframe
from .data_quality import run_quality_checks, _check, EXPECTED_COUNTS
from .data_service import load_dataset, load_offline_raw
from .query_catalog import QUERY_CATALOG, get_query_source, run_approved_query
from .services import report, rows

app = FastAPI(title="HospitalityIQ")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
Mode = Literal["live", "offline"]


def source(mode):
    return LIVE_MODE if mode == "live" else OFFLINE_MODE


@app.middleware("http")
async def observe(req, next_handler):
    start = time.monotonic()
    try:
        r = await next_handler(req)
    except Exception as e:
        logging.error(json.dumps(dict(error=type(e).__name__, path=req.url.path)))
        r = JSONResponse(
            {
                "detail": "Source unavailable. Check database credentials, views or local files."
            },
            503,
        )
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            dict(
                path=req.url.path,
                status=r.status_code,
                ms=round(1000 * (time.monotonic() - start)),
            )
        )
    )
    return r


class Health(BaseModel):
    mode: Mode
    database: str
    schema_name: str


@app.get("/api/health")
def health(mode: Mode = "offline") -> Health:
    if mode == "live":
        info = connection_status()
        return Health(
            mode=mode,
            database=info["database_name"],
            schema_name="hospitality_analytics",
        )
    return Health(mode=mode, database="CSV", schema_name="Verified exports")


@app.get("/api/filters")
def filters(mode: Mode = "offline"):
    return rows(
        load_dataset(source(mode), "products")[
            [
                "product_id",
                "product_name",
                "category_name",
                "abc_class",
                "movement_status",
            ]
        ].sort_values("product_name")
    )


class Dashboard(BaseModel, extra="allow"):
    k: dict
    table: list[dict]


@app.get("/api/dashboard/{page}")
def dashboard(
    page: Literal["overview", "abc", "movement", "inventory", "demand", "retention"],
    mode: Mode = "offline",
    start: date = date(2025, 1, 1),
    end: date = date(2025, 12, 31),
    category: str = Query("", max_length=100),
    product: int = Query(0, ge=0),
    abc: Literal["", "A", "B", "C"] = "",
    movement: Literal["", "regular", "slow-moving", "non-moving"] = "",
    status: Literal["", "completed", "cancelled"] = "",
) -> Dashboard:
    if not date(2025, 1, 1) <= start <= end <= date(2025, 12, 31):
        raise HTTPException(422, "Choose an ordered range within 2025.")

    def one(v):
        return (v,) if v else ()

    annual = page in ("abc", "movement")
    f = DashboardFilters(
        None if annual else start,
        None if annual else end,
        category_names=one(category),
        product_ids=one(product),
        abc_classes=one(abc),
        movement_statuses=one(movement),
        order_statuses=one(status) or None if page == "overview" else None,
    )
    return Dashboard(
        **report(
            DashboardContext(
                source(mode), page, DashboardFilters() if page == "retention" else f
            ),
            page,
        )
    )


@app.post("/api/data-quality/validate")
def validate(mode: Mode = "offline"):
    ctx = DashboardContext(source(mode), "quality", DashboardFilters())
    checks = rows(run_quality_checks(ctx))
    raw = {
        n: (
            read_only_dataframe(f"SELECT * FROM hospitality_analytics.{n}")
            if mode == "live"
            else load_offline_raw(n)
        )
        for n in EXPECTED_COUNTS
    }
    for i, (name, count) in enumerate(EXPECTED_COUNTS.items()):
        actual = len(raw[name])
        checks[i].update(
            status="PASS" if actual == count else "FAIL",
            details=f"observed {actual:,} / expected {count:,}",
        )
    d = raw["order_details"]
    inv = raw["inventory"]
    for title, count in {
        "Missing source values": sum(t.isna().sum().sum() for t in raw.values()),
        "Invalid quantities": (d.quantity <= 0).sum(),
        "Invalid prices": (d.unit_price <= 0).sum()
        + (raw["products"].unit_price <= 0).sum(),
        "Order references": (~d.order_id.isin(raw["orders"].order_id)).sum(),
        "Revenue reconciliation": (
            (
                d.quantity * d.unit_price * (1 - d.discount_pct / 100) - d.line_total
            ).abs()
            > 0.005001
        ).sum(),
        "Inventory balance": (
            inv.opening_stock + inv.receipts - inv.units_sold != inv.closing_stock
        ).sum(),
    }.items():
        _check(checks, title, count == 0, f"{count} exceptions")
    return dict(table=checks, time=datetime.now(timezone.utc).isoformat())


@app.get("/api/sql/queries")
def catalog():
    return [
        dict(id=q, sql=get_query_source(q), **spec) for q, spec in QUERY_CATALOG.items()
    ]


@app.post("/api/sql/execute")
def execute(query: str, mode: Mode = "offline"):
    if query not in QUERY_CATALOG:
        raise HTTPException(404, "Unknown query")
    data = run_approved_query(query, source(mode))
    return {**data, "frames": [rows(f) for f in data["frames"]]}


files = {
    str(p.relative_to(root).as_posix()): p
    for pattern in [
        "sql/**/*.sql",
        "reports/*.md",
        "reports/*.json",
        "reports/results/*.csv",
        "reports/results/01*.txt",
        "reports/**/*.pdf",
        "docs/*.md",
        "README.md",
        "PROGRESS.md",
    ]
    for p in root.glob(pattern)
    if p.is_file() and p.resolve().is_relative_to(root)
}


@app.get("/api/reports")
def reports():
    return sorted(files)


@app.get("/api/reports/download")
def download(file: str):
    if file not in files:
        raise HTTPException(404, "Unknown report")
    return FileResponse(files[file], filename=files[file].name)


class Export(BaseModel):
    records: list[dict[str, str | float | bool | None]] = Field(max_length=5000)


@app.post("/api/excel")
def excel(body: Export):
    buf = io.BytesIO()
    df = pd.DataFrame(body.records)

    def safe(x):
        return "'" + x if isinstance(x, str) and x.startswith("=") else x

    df.map(safe).rename(columns=safe).to_excel(buf, index=False, engine="openpyxl")
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
