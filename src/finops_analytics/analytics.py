"""Cost analytics: aggregation, rollups, and trend computation.

All functions operate on a DataFrame of normalized cost records with at least
the columns produced by :func:`finops_analytics.ingestion.records_to_frame`.
"""

from __future__ import annotations

import pandas as pd

from .models import CostAggregate, GroupBy


def aggregate_costs(
    frame: pd.DataFrame,
    group_by: GroupBy = GroupBy.SERVICE,
    *,
    tag_key: str | None = None,
) -> list[CostAggregate]:
    """Aggregate total cost grouped by a single dimension.

    Args:
        frame: DataFrame of cost records.
        group_by: Dimension to group on.
        tag_key: When ``group_by`` is ``TAG``, the tag key to expand.

    Returns:
        A list of :class:`CostAggregate` sorted by descending cost.
    """
    if frame.empty:
        return []

    if group_by is GroupBy.TAG:
        if not tag_key:
            raise ValueError("tag_key is required when group_by=tag")
        keys = frame["tags"].apply(
            lambda tags: (tags or {}).get(tag_key, "untagged")
        )
    else:
        keys = frame[group_by.value]

    grouped = frame.assign(_key=keys).groupby("_key")
    currency = str(frame["currency"].iloc[0]) if "currency" in frame else "USD"

    aggregates = [
        CostAggregate(
            key=str(key),
            cost=round(float(group["cost"].sum()), 4),
            currency=currency,
            record_count=int(len(group)),
        )
        for key, group in grouped
    ]
    return sorted(aggregates, key=lambda a: a.cost, reverse=True)


def daily_rollup(frame: pd.DataFrame) -> pd.Series:
    """Return total cost per day as a date-indexed Series."""
    if frame.empty:
        return pd.Series(dtype=float)
    series = frame.groupby(pd.to_datetime(frame["usage_date"]))["cost"].sum()
    series.index = series.index.date
    return series.sort_index()


def monthly_rollup(frame: pd.DataFrame) -> pd.Series:
    """Return total cost per calendar month, indexed by period string."""
    if frame.empty:
        return pd.Series(dtype=float)
    months = pd.to_datetime(frame["usage_date"]).dt.to_period("M").astype(str)
    return frame.assign(_month=months).groupby("_month")["cost"].sum().sort_index()


def month_over_month(frame: pd.DataFrame) -> pd.DataFrame:
    """Compute month-over-month spend and percentage change.

    Returns:
        A DataFrame indexed by month with ``cost``, ``prev_cost``, and
        ``mom_pct`` (month-over-month change as a fraction) columns.
    """
    monthly = monthly_rollup(frame)
    result = monthly.to_frame(name="cost")
    result["prev_cost"] = result["cost"].shift(1)
    result["mom_pct"] = (
        (result["cost"] - result["prev_cost"]) / result["prev_cost"]
    ).round(4)
    return result
