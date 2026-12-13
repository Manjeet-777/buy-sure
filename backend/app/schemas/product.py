"""Product URL resolution and normalized product schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.marketplace import ConnectorStatus

MAX_PRICE_AMOUNT = Decimal("99999999999999.99")


class DataSourceType(str, Enum):
    """Explicit origin of returned product fields."""

    LIVE_API = "live_api"
    CACHED = "cached"
    USER_PROVIDED = "user_provided"
    UNAVAILABLE = "unavailable"


class ProvenanceMetadata(BaseModel):
    """Auditability metadata attached to every resolved product payload."""

    data_source: DataSourceType
    connector_status: ConnectorStatus
    retrieved_at: datetime
    provider_name: str
    notes: Optional[str] = None


class NormalizedPrice(BaseModel):
    """Normalized pricing snapshot returned by an authorized connector."""

    currency: str = "INR"
    selling_price: Optional[Decimal] = None
    special_price: Optional[Decimal] = None
    mrp: Optional[Decimal] = None
    discount_percentage: Optional[float] = None

    @field_validator("selling_price", "special_price", "mrp")
    @classmethod
    def validate_positive_finite_price(cls, value: Optional[Decimal]) -> Optional[Decimal]:
        if value is None:
            return None
        if not value.is_finite():
            raise ValueError("Price must be a finite decimal number.")
        if value <= 0:
            raise ValueError("Price must be strictly positive.")
        if value > MAX_PRICE_AMOUNT:
            raise ValueError(f"Price exceeds maximum supported bound of {MAX_PRICE_AMOUNT}.")
        return value

    @field_validator("discount_percentage")
    @classmethod
    def validate_discount_percentage(cls, value: Optional[float]) -> Optional[float]:
        if value is None:
            return None
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("Discount percentage must be finite.")
        if value < 0 or value > 100:
            raise ValueError("Discount percentage must be between 0 and 100.")
        return value


class NormalizedProduct(BaseModel):
    """Unified product representation independent of marketplace schema."""

    marketplace_code: str
    marketplace_name: str
    external_product_id: Optional[str] = None
    canonical_url: str
    title: Optional[str] = None
    brand: Optional[str] = None
    description: Optional[str] = None
    category_path: Optional[str] = None
    image_urls: List[str] = Field(default_factory=list)
    key_specs: List[str] = Field(default_factory=list)
    offers: List[str] = Field(default_factory=list)
    price: Optional[NormalizedPrice] = None
    in_stock: Optional[bool] = None
    cod_available: Optional[bool] = None


class ProductResolveRequest(BaseModel):
    """Request payload for POST /api/v1/products/resolve."""

    url: str = Field(..., min_length=1, max_length=2048, description="HTTPS product URL from a supported marketplace")


class ProductResolveResponse(BaseModel):
    """Structured resolution output showing either live data or an honest unavailable state."""

    resolved: bool
    status_code: str
    message: str
    marketplace_code: str
    marketplace_name: str
    external_product_id: Optional[str] = None
    normalized_url: str
    product: Optional[NormalizedProduct] = None
    provenance: ProvenanceMetadata
