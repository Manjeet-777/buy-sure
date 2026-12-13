"""Product URL resolution endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.security import URLValidationError
from app.models.base import get_db
from app.schemas.product import ProductResolveRequest, ProductResolveResponse
from app.services.product_resolver import ProductResolverService

router = APIRouter(prefix="/api/v1/products", tags=["products"])


@router.post("/resolve", response_model=ProductResolveResponse)
async def resolve_product(
    payload: ProductResolveRequest,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> ProductResolveResponse:
    """
    Validate a marketplace product URL and resolve metadata via authorized connectors.

    Never fetches arbitrary URLs or scrapes storefronts. Returns honest unavailable states
    when credentials or partner API approvals are missing.
    """
    registry = MarketplaceRegistry(settings=settings)
    service = ProductResolverService(registry=registry)
    try:
        return await service.resolve(payload.url, db=db)
    except URLValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "database_error",
                "message": "Database error while recording product resolution. Please retry.",
            },
        ) from exc
