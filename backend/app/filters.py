from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DashboardFilters:
    start_date: date | None = None
    end_date: date | None = None
    month_numbers: tuple[int, ...] = ()
    quarter_numbers: tuple[int, ...] = ()
    category_names: tuple[str, ...] = ()
    product_ids: tuple[int, ...] = ()
    abc_classes: tuple[str, ...] = ()
    movement_statuses: tuple[str, ...] = ()
    order_statuses: tuple[str, ...] | None = None
