from __future__ import annotations

import pytest

from backend.app.query_catalog import (
    QUERY_CATALOG,
    approved_statements,
    get_query_source,
)


def test_every_approved_query_is_read_only() -> None:
    assert len(QUERY_CATALOG) == 10
    for query_id in QUERY_CATALOG:
        statements = approved_statements(query_id)
        assert statements
        assert all(
            statement.lstrip().upper().startswith(("SELECT", "WITH"))
            for statement in statements
        )


def test_query_source_is_fixed_project_sql() -> None:
    assert "SELECT" in get_query_source("05_abc_classification").upper()
    with pytest.raises(KeyError):
        approved_statements("arbitrary_user_sql")

