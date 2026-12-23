"""Per-rerun application context with lazy dataset loading."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from backend.app.data_service import load_dataset
from backend.app.filters import DashboardFilters


@dataclass
class DashboardContext:
    mode: str
    page_name: str
    filters: DashboardFilters
    categories: pd.DataFrame = field(default_factory=pd.DataFrame)
    products: pd.DataFrame = field(default_factory=pd.DataFrame)
    connection_info: dict[str, Any] | None = None
    _datasets: dict[str, pd.DataFrame] = field(default_factory=dict)

    def dataset(self, name: str) -> pd.DataFrame:
        if name not in self._datasets:
            self._datasets[name] = load_dataset(self.mode, name)
        return self._datasets[name]

    def seed_dataset(self, name: str, frame: pd.DataFrame) -> None:
        self._datasets[name] = frame
