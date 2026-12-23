import os, pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database import read_only_dataframe

client = TestClient(app)


@pytest.mark.parametrize("mode", ["offline", "live"])
def test_api(mode):
    if mode == "live" and not os.getenv("PGPASSWORD"):
        pytest.skip("No PostgreSQL credentials")

    def check(path, post=False):
        r = (client.post if post else client.get)(
            "/api/" + path + ("&" if "?" in path else "?") + "mode=" + mode
        )
        assert r.status_code == 200, r.text[:150]
        return r.json()

    health = check("health")
    if mode == "live":
        assert (
            health["database"] == "hospitality_demand"
            and health["schema_name"] == "hospitality_analytics"
        )
        assert read_only_dataframe("SHOW transaction_read_only").iloc[0, 0] == "on"
    assert len(check("filters")) == 100
    for page in ["overview", "abc", "movement", "inventory", "demand", "retention"]:
        d = check("dashboard/" + page)
        k = d["k"]
        print(mode, page, k, flush=True)
        assert d["table"]
        if page == "overview":
            assert [
                k[x]
                for x in "total_orders completed_orders cancelled_orders total_customers total_products".split()
            ] == [5000, 4874, 126, 500, 100]
            assert (
                round(k["total_revenue"], 2) == 3854111.1
                and round(k["cancellation_rate"], 4) == 0.0252
            )
        if page == "abc":
            assert [k[x] for x in "ABC"] == [34, 30, 36] and abs(
                k["A share %"] - 80.169
            ) < 0.001
        if page == "movement":
            assert (
                k["regular"] == 72
                and k["slow-moving"] == 28
                and not k.get("non-moving")
            )
        if page == "inventory":
            assert list(k.values()) == pytest.approx(
                [36500, 600, 0.016438, 0.959105, 35, 1551], abs=0.000001
            )
        if page == "retention":
            assert list(k.values()) == pytest.approx(
                [500, 499, 459, 0.91984, 12, 40.4858], abs=0.00001
            )
        if page == "demand":
            assert len(d["table"]) == 96
    assert len(check("dashboard/demand?end=2025-01-31")["monthly"]) == 1
    q = check("sql/queries")
    assert len(q) == 10
    for item in q:
        r = check("sql/execute?query=" + item["id"], True)
        assert r["frames"] or r["text_output"]
    checks = check("data-quality/validate", True)["table"]
    assert not [x for x in checks if x["status"] != "PASS"]


def test_controls():
    assert client.post("/api/sql/execute?query=DELETE").status_code == 404
    assert client.get("/api/dashboard/overview?start=2026-01-01").status_code == 422
    assert client.get("/api/reports/download?file=../.env").status_code == 404
    assert client.get("/api/reports/download?file=docs/ER_DIAGRAM.md").is_success
    assert client.post("/api/excel", json={"records": [{"x": 3}]}).content.startswith(
        b"PK"
    )
