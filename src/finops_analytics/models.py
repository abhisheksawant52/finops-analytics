"""Domain models shared across ingestion, analytics, and the API.

All monetary amounts are expressed in the record's own ``currency`` and are not
converted; currency normalization is left to the analytics layer where a rate
table is available.
"""

from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class CloudProvider(str, Enum):
    """Supported cloud billing providers."""

    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class GroupBy(str, Enum):
    """Dimensions cost data can be aggregated by."""

    SERVICE = "service"
    ACCOUNT = "account"
    REGION = "region"
    PROVIDER = "provider"
    TAG = "tag"


class CostRecord(BaseModel):
    """A single normalized line of cloud spend for one day.

    This is the common schema every provider's billing export is mapped into
    before it is written to the analytics store.
    """

    usage_date: date = Field(description="Usage/billing date (UTC).")
    provider: CloudProvider = Field(description="Originating cloud provider.")
    account: str = Field(description="Account / subscription / project id.")
    service: str = Field(description="Billed service (e.g. AmazonEC2).")
    region: str = Field(default="global", description="Cloud region.")
    tags: dict[str, str] = Field(default_factory=dict, description="Resource tags.")
    usage_amount: float = Field(default=0.0, description="Usage quantity.")
    usage_unit: str = Field(default="", description="Usage unit (e.g. GB-Hours).")
    cost: float = Field(description="Amortized/blended cost for the day.")
    currency: str = Field(default="USD", description="ISO 4217 currency code.")


class CostQuery(BaseModel):
    """Filter/aggregation parameters for a cost query."""

    start_date: date = Field(description="Inclusive start of the date range.")
    end_date: date = Field(description="Inclusive end of the date range.")
    group_by: GroupBy = Field(default=GroupBy.SERVICE, description="Group dimension.")
    provider: CloudProvider | None = Field(default=None, description="Provider filter.")
    account: str | None = Field(default=None, description="Account filter.")
    tag_key: str | None = Field(
        default=None, description="Tag key to group on when group_by=tag."
    )


class CostAggregate(BaseModel):
    """A single aggregated cost bucket returned by a query."""

    key: str = Field(description="Value of the grouping dimension.")
    cost: float = Field(description="Total cost for the bucket.")
    currency: str = Field(default="USD", description="Currency of the total.")
    record_count: int = Field(default=0, description="Number of source records.")


class Anomaly(BaseModel):
    """A detected cost anomaly for a single time point."""

    usage_date: date = Field(description="Date the anomaly occurred.")
    key: str = Field(description="Series identifier (e.g. service name).")
    observed: float = Field(description="Observed cost.")
    expected: float = Field(description="Baseline (rolling mean) cost.")
    zscore: float = Field(description="Signed z-score of the observation.")
    severity: str = Field(default="medium", description="low | medium | high.")
