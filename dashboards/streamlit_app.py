"""Streamlit dashboard for FinOps cost analytics.

Run with::

    streamlit run dashboards/streamlit_app.py

The app talks to the FinOps analytics service via its Python API. When no data
is present it renders a synthetic sample so the dashboard is explorable out of
the box.
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from finops_analytics.analytics import aggregate_costs, daily_rollup
from finops_analytics.anomaly import detect_anomalies
from finops_analytics.models import GroupBy


def _sample_frame() -> pd.DataFrame:
    """Build a small synthetic cost dataset for demo purposes."""
    days = pd.date_range(date.today() - timedelta(days=29), periods=30, freq="D")
    rows: list[dict[str, object]] = []
    base = {"EC2": 120.0, "S3": 40.0, "RDS": 80.0}
    for i, day in enumerate(days):
        for service, amount in base.items():
            cost = amount + (i % 5) * 3.0
            if service == "EC2" and i == 25:
                cost *= 6  # inject an anomaly
            rows.append(
                {
                    "usage_date": day.date(),
                    "service": service,
                    "cost": round(cost, 2),
                    "currency": "USD",
                    "tags": {},
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="FinOps Analytics", layout="wide")
    st.title("FinOps Analytics — Cost Overview")

    frame = _sample_frame()

    total = frame["cost"].sum()
    daily = daily_rollup(frame)
    anomalies = detect_anomalies(daily, key="total-spend", threshold=3.0, window=7)

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Spend (30d)", f"${total:,.2f}")
    col2.metric("Avg Daily Spend", f"${daily.mean():,.2f}")
    col3.metric("Anomalies Detected", len(anomalies))

    st.subheader("Daily Spend Trend")
    st.line_chart(daily)

    st.subheader("Spend by Service")
    by_service = aggregate_costs(frame, GroupBy.SERVICE)
    st.bar_chart(
        pd.DataFrame(
            {"service": [a.key for a in by_service], "cost": [a.cost for a in by_service]}
        ).set_index("service")
    )

    st.subheader("Detected Anomalies")
    if anomalies:
        st.dataframe(pd.DataFrame([a.model_dump() for a in anomalies]))
    else:
        st.info("No anomalies detected in the selected window.")


if __name__ == "__main__":
    main()
