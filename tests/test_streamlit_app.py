from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_offline_app_renders_all_pages() -> None:
    app_path = Path(__file__).parents[1] / "dashboard" / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()
    assert not app.exception
    assert [radio.label for radio in app.radio] == ["Data source", "Navigate"]

    for page_name in (
        "Executive Overview",
        "ABC Classification",
        "Product Movement",
        "Inventory Intelligence",
        "Demand Trends",
        "Customer Cohorts",
        "Data Quality",
        "SQL Explorer",
        "Reports & Downloads",
        "About & Data Guide",
    ):
        page_navigation = next(
            radio
            for radio in app.radio
            if radio.label == "Navigate"
        )
        page_navigation.set_value(page_name).run()
        assert not app.exception, f"{page_name}: {app.exception}"

    page_navigation = next(
        radio
        for radio in app.radio
        if radio.label == "Navigate"
    )
    page_navigation.set_value("SQL Explorer").run()
    load_result = next(
        button
        for button in app.button
        if button.label == "Load saved result"
    )
    load_result.click().run()
    assert not app.exception
    assert any("saved result export" in info.value for info in app.info)


def test_live_mode_requires_credentials_and_does_not_fallback(
    monkeypatch,
) -> None:
    monkeypatch.setenv("PGHOST", "localhost")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.setenv("PGUSER", "")
    monkeypatch.setenv("PGPASSWORD", "")
    monkeypatch.setenv("PGDATABASE", "hospitality_demand")
    app_path = Path(__file__).parents[1] / "dashboard" / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=45).run()
    app.radio[0].set_value("Live PostgreSQL").run()

    assert not app.exception
    assert any("Live PostgreSQL mode is not configured" in error.value for error in app.error)
    assert not any("Offline demonstration mode uses checked-in" in info.value for info in app.info)
