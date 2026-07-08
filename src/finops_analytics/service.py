"""Service layer orchestrating ingestion, analytics, and anomaly detection.

The :class:`AnalyticsService` is the single collaborator the API depends on; it
wires together the repository, analytics functions, and the anomaly detector.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from pathlib import Path

from .analytics import aggregate_costs, daily_rollup
from .anomaly import detect_anomalies
from .config import Settings, get_settings
from .ingestion import ingest_path
from .models import (
    Anomaly,
    CloudProvider,
    CostAggregate,
    CostQuery,
    GroupBy,
)
from .repository import CostRepository

logger = logging.getLogger(__name__)


class AnalyticsService:
    """High-level operations backing the FinOps API."""

    def __init__(
        self,
        repository: CostRepository | None = None,
        settings: Settings | None = None,
    ) -> None:
        """Create the service.

        Args:
            repository: Cost data store; a fresh in-memory store if omitted.
            settings: Application settings; loaded from env if omitted.
        """
        self.settings = settings or get_settings()
        self.repository = repository or CostRepository(self.settings.database_url)

    def query_costs(self, cost_query: CostQuery) -> list[CostAggregate]:
        """Return aggregated costs for a query."""
        frame = self.repository.query(cost_query)
        return aggregate_costs(
            frame, cost_query.group_by, tag_key=cost_query.tag_key
        )

    def list_anomalies(
        self,
        start: date,
        end: date,
        provider: CloudProvider | None = None,
    ) -> list[Anomaly]:
        """Detect anomalies in daily spend over a date range."""
        query = CostQuery(
            start_date=start,
            end_date=end,
            group_by=GroupBy.SERVICE,
            provider=provider,
        )
        frame = self.repository.query(query)
        if frame.empty:
            return []
        series = daily_rollup(frame)
        return detect_anomalies(
            series,
            key="total-spend",
            threshold=self.settings.anomaly_zscore_threshold,
            window=self.settings.anomaly_window,
        )

    def run_ingestion(self, path: str | Path, provider: CloudProvider) -> int:
        """Ingest a billing export file and persist the records.

        Returns:
            The number of records written to the store.
        """
        records = ingest_path(path, provider)
        written = self.repository.add_records(records)
        logger.info("Ingestion complete provider=%s written=%d", provider.value, written)
        return written


def default_date_range(days: int = 30) -> tuple[date, date]:
    """Return an inclusive ``(start, end)`` range ending today."""
    end = date.today()
    return end - timedelta(days=days), end
