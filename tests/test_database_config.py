from __future__ import annotations

import pytest

from backend.app.config import ConfigurationError, get_database_settings


def test_live_configuration_rejects_the_separate_database(
    monkeypatch,
) -> None:
    monkeypatch.setenv("PGDATABASE", "hospitality_analytics")

    with pytest.raises(ConfigurationError, match="must be hospitality_demand"):
        get_database_settings()
