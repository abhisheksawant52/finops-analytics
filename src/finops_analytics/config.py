"""Application configuration backed by environment variables.

Settings are loaded from the process environment and an optional ``.env`` file
using :mod:`pydantic_settings`. See ``.env.example`` for the full list of
supported variables.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the FinOps analytics service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Service ---------------------------------------------------------
    app_name: str = Field(default="finops-analytics", description="Service name.")
    host: str = Field(default="0.0.0.0", description="Bind address for the API.")
    port: int = Field(default=8000, description="Bind port for the API.")
    log_level: str = Field(default="INFO", description="Root log level.")

    # --- Storage ---------------------------------------------------------
    database_url: str = Field(
        default="postgresql+psycopg://finops:finops@localhost:5432/finops",
        description="SQLAlchemy database URL for the analytics store.",
    )

    # --- Cloud provider credential references ----------------------------
    # These are references only; no secrets are stored in the codebase.
    aws_region: str = Field(default="us-east-1", description="Default AWS region.")
    cur_s3_bucket: str = Field(
        default="",
        description="S3 bucket holding AWS Cost and Usage Report (CUR) exports.",
    )
    azure_storage_account: str = Field(
        default="",
        description="Azure storage account for Cost Management exports.",
    )
    gcp_billing_bucket: str = Field(
        default="",
        description="GCS bucket holding GCP billing exports.",
    )

    # --- Analytics / anomaly detection -----------------------------------
    anomaly_zscore_threshold: float = Field(
        default=3.0,
        description="Absolute z-score above which a data point is an anomaly.",
    )
    anomaly_window: int = Field(
        default=7,
        description="Rolling window (in periods) for mean/std baselines.",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
