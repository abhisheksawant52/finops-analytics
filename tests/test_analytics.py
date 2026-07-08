"""Tests for cost aggregation and rollups."""

from __future__ import annotations

import pandas as pd

from finops_analytics.analytics import aggregate_costs, month_over_month
from finops_analytics.models import GroupBy


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"usage_date": "2026-01-01", "service": "EC2", "cost": 10.0, "currency": "USD", "tags": {}},
            {"usage_date": "2026-01-02", "service": "EC2", "cost": 15.0, "currency": "USD", "tags": {}},
            {"usage_date": "2026-02-01", "service": "S3", "cost": 5.0, "currency": "USD", "tags": {}},
        ]
    )


def test_aggregate_by_service() -> None:
    aggregates = aggregate_costs(_frame(), GroupBy.SERVICE)
    by_key = {a.key: a.cost for a in aggregates}
    assert by_key["EC2"] == 25.0
    assert by_key["S3"] == 5.0
    # Sorted descending by cost.
    assert aggregates[0].key == "EC2"


def test_month_over_month() -> None:
    mom = month_over_month(_frame())
    assert mom.loc["2026-01", "cost"] == 25.0
    assert mom.loc["2026-02", "cost"] == 5.0
    assert mom.loc["2026-02", "mom_pct"] == round((5.0 - 25.0) / 25.0, 4)
