import pandas as pd


def _cohort_columns(frame: pd.DataFrame) -> pd.DataFrame:
    aliases = {
        "cohort_age_months": "cohort_age_month",
        "retention_pct": "retention_rate",
        "active_customers": "retained_customers",
        "eligible_cohorts_retained_customers": "weighted_retained_customers",
        "eligible_cohorts_size": "weighted_cohort_customers",
        "eligible_cohorts_weighted_retention_pct": "weighted_retention_rate",
    }
    renamed = frame.rename(
        columns={
            old: new
            for old, new in aliases.items()
            if old in frame and new not in frame
        }
    ).copy()
    required = {
        "cohort_month",
        "cohort_age_month",
        "retention_rate",
    }
    missing = required.difference(renamed.columns)
    if missing:
        raise ValueError(
            "Cohort dataset is missing required columns: " + ", ".join(sorted(missing))
        )
    if "retention_pct" in frame:
        renamed["retention_rate"] = (
            pd.to_numeric(
                renamed["retention_rate"],
                errors="coerce",
            )
            / 100
        )
    weighted_pct = "eligible_cohorts_weighted_retention_pct"
    if weighted_pct in frame:
        renamed["weighted_retention_rate"] = (
            pd.to_numeric(
                renamed["weighted_retention_rate"],
                errors="coerce",
            )
            / 100
        )
    return renamed
