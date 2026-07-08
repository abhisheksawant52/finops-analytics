"""FastAPI application exposing the FinOps analytics API."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, Query
from pydantic import BaseModel

from . import __version__
from .config import Settings, get_settings
from .logging_config import configure_logging
from .models import Anomaly, CloudProvider, CostAggregate, CostQuery, GroupBy
from .service import AnalyticsService, default_date_range

logger = logging.getLogger(__name__)


class IngestRequest(BaseModel):
    """Body for POST /v1/ingest."""

    path: str
    provider: CloudProvider = CloudProvider.AWS


class IngestResponse(BaseModel):
    """Result of an ingestion run."""

    records_written: int
    provider: CloudProvider


def get_service() -> AnalyticsService:
    """FastAPI dependency returning the shared service instance."""
    return _service


_service: AnalyticsService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize logging and service state on startup."""
    settings = get_settings()
    configure_logging(settings.log_level)
    global _service
    _service = AnalyticsService(settings=settings)
    logger.info("finops-analytics %s started", __version__)
    yield
    logger.info("finops-analytics shutting down")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory.

    Args:
        settings: Optional settings override (mainly for tests).

    Returns:
        A configured :class:`fastapi.FastAPI` instance.
    """
    app = FastAPI(
        title="FinOps Analytics API",
        version=__version__,
        summary="Query cloud cost analytics and detected anomalies.",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        """Liveness probe."""
        return {"status": "ok", "version": __version__}

    @app.get("/ready", tags=["ops"])
    def ready() -> dict[str, str]:
        """Readiness probe."""
        return {"status": "ready"}

    @app.get("/v1/costs", response_model=list[CostAggregate], tags=["costs"])
    def get_costs(
        start_date: date | None = Query(default=None),
        end_date: date | None = Query(default=None),
        group_by: GroupBy = Query(default=GroupBy.SERVICE),
        provider: CloudProvider | None = Query(default=None),
        account: str | None = Query(default=None),
        tag_key: str | None = Query(default=None),
        service: AnalyticsService = Depends(get_service),
    ) -> list[CostAggregate]:
        """Return aggregated costs for the given filters and grouping."""
        if start_date is None or end_date is None:
            start_date, end_date = default_date_range()
        query = CostQuery(
            start_date=start_date,
            end_date=end_date,
            group_by=group_by,
            provider=provider,
            account=account,
            tag_key=tag_key,
        )
        return service.query_costs(query)

    @app.get("/v1/anomalies", response_model=list[Anomaly], tags=["anomalies"])
    def get_anomalies(
        start_date: date | None = Query(default=None),
        end_date: date | None = Query(default=None),
        provider: CloudProvider | None = Query(default=None),
        service: AnalyticsService = Depends(get_service),
    ) -> list[Anomaly]:
        """List detected cost anomalies over the given date range."""
        if start_date is None or end_date is None:
            start_date, end_date = default_date_range()
        return service.list_anomalies(start_date, end_date, provider)

    @app.post("/v1/ingest", response_model=IngestResponse, tags=["ingest"])
    def post_ingest(
        request: IngestRequest,
        service: AnalyticsService = Depends(get_service),
    ) -> IngestResponse:
        """Trigger an ingestion run for a billing export file."""
        written = service.run_ingestion(request.path, request.provider)
        return IngestResponse(records_written=written, provider=request.provider)

    return app


app = create_app()
