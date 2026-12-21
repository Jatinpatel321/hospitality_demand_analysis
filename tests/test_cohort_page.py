from __future__ import annotations

import pandas as pd
import pytest

from dashboard.app_pages.cohorts import _cohort_columns


def test_cohort_percent_export_retains_weighted_denominator() -> None:
    frame = pd.DataFrame(
        {
            "cohort_month": ["2025-01-01", "2025-02-01"],
            "activity_month": ["2025-02-01", "2025-03-01"],
            "cohort_age_month": [1, 1],
            "cohort_size": [165, 105],
            "retained_customers": [86, 37],
            "retention_pct": [52.1212, 35.2381],
            "eligible_cohorts_retained_customers": [200, 200],
            "eligible_cohorts_size": [494, 494],
            "eligible_cohorts_weighted_retention_pct": [40.4858, 40.4858],
        }
    )
    normalized = _cohort_columns(frame)

    assert normalized["retention_rate"].tolist() == pytest.approx(
        [0.521212, 0.352381]
    )
    assert normalized["weighted_retained_customers"].tolist() == [200, 200]
    assert normalized["weighted_cohort_customers"].tolist() == [494, 494]
    assert normalized["weighted_retention_rate"].tolist() == pytest.approx(
        [0.404858, 0.404858]
    )
