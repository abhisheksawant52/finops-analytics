"""Tests for z-score anomaly detection."""

from __future__ import annotations

import pandas as pd

from finops_analytics.anomaly import detect_anomalies


def _series_with_spike() -> pd.Series:
    dates = pd.date_range("2026-01-01", periods=20, freq="D")
    values = [100.0] * 20
    values[15] = 1000.0  # clear spike
    return pd.Series(values, index=dates)


def test_detects_spike() -> None:
    anomalies = detect_anomalies(_series_with_spike(), threshold=3.0, window=7)
    assert len(anomalies) == 1
    assert anomalies[0].usage_date.isoformat() == "2026-01-16"
    assert anomalies[0].zscore > 3.0


def test_flat_series_has_no_anomalies() -> None:
    dates = pd.date_range("2026-01-01", periods=20, freq="D")
    flat = pd.Series([50.0] * 20, index=dates)
    assert detect_anomalies(flat, threshold=3.0, window=7) == []
