"""Application configuration and repository paths."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = PROJECT_ROOT / "data" / "raw"
RESULTS_ROOT = PROJECT_ROOT / "reports" / "results"
EXPECTED_DATABASE = "hospitality_demand"
PROJECT_SCHEMA = "hospitality_analytics"
LIVE_MODE = "Live PostgreSQL"
OFFLINE_MODE = "Offline demonstration"

load_dotenv(PROJECT_ROOT / ".env", override=False)


class ConfigurationError(ValueError):
    """Raised when live database configuration is missing or unsafe."""


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    username: str
    password: str


def get_database_settings() -> DatabaseSettings:
    database = os.getenv("PGDATABASE", EXPECTED_DATABASE)
    if database != EXPECTED_DATABASE:
        raise ConfigurationError(
            "PGDATABASE must be hospitality_demand. "
            "The separate hospitality_analytics database is not the project target."
        )

    host = os.getenv("PGHOST", "localhost").strip()
    username = os.getenv("PGUSER", "").strip()
    password = os.getenv("PGPASSWORD", "")
    raw_port = os.getenv("PGPORT", "5432").strip()
    if not host or not username or not password:
        missing = [
            name
            for name, value in (
                ("PGHOST", host),
                ("PGUSER", username),
                ("PGPASSWORD", password),
            )
            if not value
        ]
        raise ConfigurationError(
            "Live PostgreSQL mode requires "
            + ", ".join(missing)
            + ". Configure them in an ignored .env file or the process environment."
        )

    try:
        port = int(raw_port)
    except ValueError as exc:
        raise ConfigurationError("PGPORT must be an integer.") from exc
    if not 1 <= port <= 65535:
        raise ConfigurationError("PGPORT must be between 1 and 65535.")

    return DatabaseSettings(
        host=host,
        port=port,
        database=database,
        username=username,
        password=password,
    )
