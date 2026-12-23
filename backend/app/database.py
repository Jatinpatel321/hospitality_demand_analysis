"""Read-only PostgreSQL access for approved dashboard queries."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd
from functools import cache
from sqlalchemy import URL, create_engine, text
from sqlalchemy.engine import Engine

from backend.app.config import DatabaseSettings, PROJECT_SCHEMA, get_database_settings


@cache
def _engine(
    host: str,
    port: int,
    database: str,
    username: str,
    password: str,
) -> Engine:
    url = URL.create(
        "postgresql+psycopg",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    )
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=1,
        connect_args={"connect_timeout": 5},
        hide_parameters=True,
    )


def _settings() -> DatabaseSettings:
    return get_database_settings()


def _read_only_results(
    statements: Sequence[tuple[str, Mapping[str, Any] | None]],
) -> list[pd.DataFrame]:
    settings = _settings()
    engine = _engine(
        settings.host,
        settings.port,
        settings.database,
        settings.username,
        settings.password,
    )
    frames: list[pd.DataFrame] = []
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            connection.exec_driver_sql(
                f"SET LOCAL search_path TO {PROJECT_SCHEMA}, public"
            )
            connection.exec_driver_sql("SET LOCAL statement_timeout = '15s'")
            if connection.exec_driver_sql(
                "SELECT current_database(), current_schema()"
            ).one() != (settings.database, PROJECT_SCHEMA):
                raise RuntimeError("Unexpected database or schema")
            for sql, parameters in statements:
                frames.append(
                    pd.read_sql_query(
                        text(sql),
                        connection,
                        params=parameters,
                    )
                )
        finally:
            transaction.rollback()
    return frames


def read_only_dataframe(
    sql: str,
    parameters: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    """Run a single SQL statement inside a read-only transaction."""
    return _read_only_results([(sql, parameters)])[0]


def read_only_statements(
    statements: Sequence[tuple[str, Mapping[str, Any] | None]],
) -> list[pd.DataFrame]:
    """Run a sequence of approved statements in one read-only transaction."""
    return _read_only_results(statements)


def connection_status() -> dict[str, Any]:
    status = read_only_dataframe(
        """
        SELECT current_database() AS database_name,
               current_user AS database_user,
               current_setting('search_path') AS search_path,
               version() AS server_version,
               to_regnamespace(:project_schema) IS NOT NULL AS project_schema_exists,
               has_schema_privilege(current_user, :project_schema, 'USAGE')
                   AS project_schema_usage
        """,
        {"project_schema": PROJECT_SCHEMA},
    )
    if status.empty:
        raise RuntimeError("The database status query returned no row.")
    return status.iloc[0].to_dict()


def clear_engine_cache() -> None:
    _engine.cache_clear()
