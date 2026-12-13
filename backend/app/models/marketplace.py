"""Marketplace registry ORM model (PostgreSQL-ready)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MarketplaceRecord(Base):
    """Persistent record of supported marketplaces and their connector status."""

    __tablename__ = "marketplaces"

    code: Mapped[str] = mapped_column(String(48), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    country_code: Mapped[str] = mapped_column(String(8), nullable=False, default="IN")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    connector_status: Mapped[str] = mapped_column(String(32), nullable=False)
    allowed_domains: Mapped[list] = mapped_column(JSONVariant, nullable=False, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
