"""Billing data ingestion pipeline.

Loads raw cloud billing exports (AWS CUR, Azure Cost Management, GCP billing),
normalizes each into the common :class:`~finops_analytics.models.CostRecord`
schema, and writes the result to the analytics store.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd

from .config import get_settings
from .logging_config import configure_logging
from .models import CloudProvider, CostRecord

logger = logging.getLogger(__name__)

# Column maps translating each provider's export headers into CostRecord fields.
_AWS_CUR_MAP = {
    "lineItem/UsageStartDate": "usage_date",
    "lineItem/UsageAccountId": "account",
    "product/ProductName": "service",
    "product/region": "region",
    "lineItem/UsageAmount": "usage_amount",
    "pricing/unit": "usage_unit",
    "lineItem/UnblendedCost": "cost",
    "lineItem/CurrencyCode": "currency",
}
_AZURE_MAP = {
    "Date": "usage_date",
    "SubscriptionId": "account",
    "MeterCategory": "service",
    "ResourceLocation": "region",
    "Quantity": "usage_amount",
    "UnitOfMeasure": "usage_unit",
    "CostInBillingCurrency": "cost",
    "BillingCurrency": "currency",
}
_GCP_MAP = {
    "usage_start_time": "usage_date",
    "project.id": "account",
    "service.description": "service",
    "location.region": "region",
    "usage.amount": "usage_amount",
    "usage.unit": "usage_unit",
    "cost": "cost",
    "currency": "currency",
}


def _read_any(path: Path) -> pd.DataFrame:
    """Read a parquet or CSV file into a DataFrame based on its suffix."""
    if path.suffix.lower() in {".parquet", ".pq"}:
        return pd.read_parquet(path)
    return pd.read_csv(path)


def _normalize(frame: pd.DataFrame, column_map: dict[str, str]) -> list[CostRecord]:
    """Map provider columns to CostRecord fields and build records."""
    present = {src: dst for src, dst in column_map.items() if src in frame.columns}
    renamed = frame.rename(columns=present)[list(present.values())].copy()
    renamed["usage_date"] = pd.to_datetime(renamed["usage_date"]).dt.date

    records: list[CostRecord] = []
    for row in renamed.to_dict(orient="records"):
        records.append(
            CostRecord(
                usage_date=row["usage_date"],
                provider=CloudProvider(str(row.pop("provider", "aws"))),
                account=str(row.get("account", "unknown")),
                service=str(row.get("service", "unknown")),
                region=str(row.get("region", "global")),
                tags={},
                usage_amount=float(row.get("usage_amount", 0.0) or 0.0),
                usage_unit=str(row.get("usage_unit", "")),
                cost=float(row.get("cost", 0.0) or 0.0),
                currency=str(row.get("currency", "USD")),
            )
        )
    return records


def load_aws_cur(path: str | Path) -> list[CostRecord]:
    """Load an AWS Cost and Usage Report (parquet or CSV)."""
    frame = _read_any(Path(path)).assign(provider="aws")
    logger.info("Loaded AWS CUR rows=%d path=%s", len(frame), path)
    return _normalize(frame, {**_AWS_CUR_MAP, "provider": "provider"})


def load_azure_export(path: str | Path) -> list[CostRecord]:
    """Load an Azure Cost Management export (parquet or CSV)."""
    frame = _read_any(Path(path)).assign(provider="azure")
    logger.info("Loaded Azure export rows=%d path=%s", len(frame), path)
    return _normalize(frame, {**_AZURE_MAP, "provider": "provider"})


def load_gcp_export(path: str | Path) -> list[CostRecord]:
    """Load a GCP billing export (parquet or CSV)."""
    frame = _read_any(Path(path)).assign(provider="gcp")
    logger.info("Loaded GCP export rows=%d path=%s", len(frame), path)
    return _normalize(frame, {**_GCP_MAP, "provider": "provider"})


def records_to_frame(records: list[CostRecord]) -> pd.DataFrame:
    """Convert CostRecord objects into a DataFrame for analytics."""
    return pd.DataFrame([r.model_dump() for r in records])


def ingest_path(path: str | Path, provider: CloudProvider) -> list[CostRecord]:
    """Load and normalize a single export file for the given provider."""
    loaders = {
        CloudProvider.AWS: load_aws_cur,
        CloudProvider.AZURE: load_azure_export,
        CloudProvider.GCP: load_gcp_export,
    }
    return loaders[provider](path)


def main() -> None:
    """CLI entrypoint for the ``finops-ingest`` console script."""
    settings = get_settings()
    configure_logging(settings.log_level)

    parser = argparse.ArgumentParser(description="Ingest cloud billing exports.")
    parser.add_argument("path", help="Path to a billing export (parquet/csv).")
    parser.add_argument(
        "--provider",
        choices=[p.value for p in CloudProvider],
        default=CloudProvider.AWS.value,
        help="Cloud provider that produced the export.",
    )
    args = parser.parse_args()

    records = ingest_path(args.path, CloudProvider(args.provider))
    logger.info("Normalized %d cost records from %s", len(records), args.path)


if __name__ == "__main__":  # pragma: no cover
    main()
