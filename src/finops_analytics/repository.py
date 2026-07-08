"""Data access layer for cost records backed by SQLAlchemy.

The repository persists normalized :class:`~finops_analytics.models.CostRecord`
rows and exposes typed query helpers used by the service layer. For local
development and tests it defaults to an in-memory SQLite engine.
"""

from __future__ import annotations

import json
from datetime import date

import pandas as pd
from sqlalchemy import (
    Date,
    Float,
    Integer,
    String,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .models import CloudProvider, CostQuery, CostRecord


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


class CostRecordRow(Base):
    """ORM mapping for a normalized cost record."""

    __tablename__ = "cost_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usage_date: Mapped[date] = mapped_column(Date, index=True)
    provider: Mapped[str] = mapped_column(String(16), index=True)
    account: Mapped[str] = mapped_column(String(64), index=True)
    service: Mapped[str] = mapped_column(String(128), index=True)
    region: Mapped[str] = mapped_column(String(64), default="global")
    tags: Mapped[str] = mapped_column(String, default="{}")
    usage_amount: Mapped[float] = mapped_column(Float, default=0.0)
    usage_unit: Mapped[str] = mapped_column(String(32), default="")
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    currency: Mapped[str] = mapped_column(String(8), default="USD")


class CostRepository:
    """Persist and query cost records."""

    def __init__(self, database_url: str = "sqlite+pysqlite:///:memory:") -> None:
        """Create the repository and ensure the schema exists.

        Args:
            database_url: SQLAlchemy database URL.
        """
        self._engine = create_engine(database_url, future=True)
        Base.metadata.create_all(self._engine)

    def add_records(self, records: list[CostRecord]) -> int:
        """Persist a batch of cost records and return the count written."""
        with Session(self._engine) as session:
            rows = [
                CostRecordRow(
                    usage_date=r.usage_date,
                    provider=r.provider.value,
                    account=r.account,
                    service=r.service,
                    region=r.region,
                    tags=json.dumps(r.tags),
                    usage_amount=r.usage_amount,
                    usage_unit=r.usage_unit,
                    cost=r.cost,
                    currency=r.currency,
                )
                for r in records
            ]
            session.add_all(rows)
            session.commit()
            return len(rows)

    def query(self, cost_query: CostQuery) -> pd.DataFrame:
        """Return cost records matching a query as a DataFrame."""
        stmt = select(CostRecordRow).where(
            CostRecordRow.usage_date >= cost_query.start_date,
            CostRecordRow.usage_date <= cost_query.end_date,
        )
        if cost_query.provider is not None:
            stmt = stmt.where(CostRecordRow.provider == cost_query.provider.value)
        if cost_query.account is not None:
            stmt = stmt.where(CostRecordRow.account == cost_query.account)

        with Session(self._engine) as session:
            rows = session.execute(stmt).scalars().all()

        return pd.DataFrame(
            [
                {
                    "usage_date": row.usage_date,
                    "provider": row.provider,
                    "account": row.account,
                    "service": row.service,
                    "region": row.region,
                    "tags": json.loads(row.tags or "{}"),
                    "usage_amount": row.usage_amount,
                    "usage_unit": row.usage_unit,
                    "cost": row.cost,
                    "currency": row.currency,
                }
                for row in rows
            ]
        )

    def total_cost(
        self, start: date, end: date, provider: CloudProvider | None = None
    ) -> float:
        """Return the total cost across a date range."""
        stmt = select(func.coalesce(func.sum(CostRecordRow.cost), 0.0)).where(
            CostRecordRow.usage_date >= start,
            CostRecordRow.usage_date <= end,
        )
        if provider is not None:
            stmt = stmt.where(CostRecordRow.provider == provider.value)
        with Session(self._engine) as session:
            return float(session.execute(stmt).scalar_one())
