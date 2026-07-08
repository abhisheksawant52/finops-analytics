"""Cost anomaly detection.

The default detector uses a rolling-window z-score: for each point we compute
the mean and standard deviation of the preceding ``window`` points and flag any
observation whose absolute z-score exceeds a threshold. An optional seasonal
decomposition helper is provided for weekly patterns.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .models import Anomaly


def _severity(abs_z: float, threshold: float) -> str:
    """Map an absolute z-score to a coarse severity label."""
    if abs_z >= threshold * 2:
        return "high"
    if abs_z >= threshold * 1.5:
        return "medium"
    return "low"


def detect_anomalies(
    series: pd.Series,
    *,
    key: str = "series",
    threshold: float = 3.0,
    window: int = 7,
) -> list[Anomaly]:
    """Detect anomalies in a daily cost series using a rolling z-score.

    Args:
        series: A pandas Series indexed by date with cost values.
        key: Identifier stored on each returned :class:`Anomaly`.
        threshold: Absolute z-score above which a point is anomalous.
        window: Number of trailing periods used for the rolling baseline.

    Returns:
        A list of :class:`Anomaly` objects, one per flagged point.
    """
    if series.empty:
        return []

    series = series.sort_index().astype(float)
    rolling = series.rolling(window=window, min_periods=max(2, window // 2))
    mean = rolling.mean().shift(1)
    std = rolling.std(ddof=0).shift(1)

    anomalies: list[Anomaly] = []
    for idx, value in series.items():
        baseline = mean.get(idx, np.nan)
        spread = std.get(idx, np.nan)
        if np.isnan(baseline) or np.isnan(spread) or spread == 0:
            continue
        zscore = float((value - baseline) / spread)
        if abs(zscore) >= threshold:
            anomalies.append(
                Anomaly(
                    usage_date=pd.Timestamp(idx).date(),
                    key=key,
                    observed=float(value),
                    expected=float(baseline),
                    zscore=round(zscore, 3),
                    severity=_severity(abs(zscore), threshold),
                )
            )
    return anomalies


def seasonal_baseline(series: pd.Series, period: int = 7) -> pd.Series:
    """Return a simple seasonal baseline by period-of-week averaging.

    This is a lightweight alternative to a full STL decomposition: each point's
    baseline is the mean of all points sharing its position in the cycle.

    Args:
        series: Daily cost series indexed by date.
        period: Seasonal period length (7 = weekly).

    Returns:
        A Series aligned to ``series`` holding the seasonal baseline.
    """
    if series.empty:
        return series
    series = series.sort_index().astype(float)
    positions = np.arange(len(series)) % period
    baseline = series.groupby(positions).transform("mean")
    baseline.index = series.index
    return baseline
