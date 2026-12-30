"""Product URL resolution endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings, get_settings
from app.core.rate_limit import inbound_rate_limiter
from app.core.security import URLValidationError
from app.models.base import get_db
from app.models.product import Product
from app.schemas.product import ProductResolveRequest, ProductResolveResponse
from app.schemas.youtube import ProductVideosResponse
from app.services.product_resolver import ProductResolverService
from app.services.youtube_video_service import YouTubeVideoService

router = APIRouter(prefix="/api/v1/products", tags=["products"])


@router.post("/resolve", response_model=ProductResolveResponse)
async def resolve_product(
    payload: ProductResolveRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> ProductResolveResponse:
    """
    Validate a marketplace product URL and resolve metadata via authorized connectors.

    Never fetches arbitrary URLs or scrapes storefronts. Returns honest unavailable states
    when credentials or partner API approvals are missing.
    """
    if settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        if not inbound_rate_limiter.allow(client_ip, settings.rate_limit_requests_per_minute):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "code": "rate_limit_exceeded",
                    "message": "Too many product resolution requests. Please retry later.",
                },
            )

    registry = MarketplaceRegistry(settings=settings)
    service = ProductResolverService(registry=registry, settings=settings)
    http_client = getattr(request.app.state, "http_client", None)
    try:
        return await service.resolve(payload.url, db=db, client=http_client)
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


@router.get("/{product_id}/videos", response_model=ProductVideosResponse)
async def get_product_videos(
    product_id: str,
    request: Request,
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> ProductVideosResponse:
    """Discover relevant YouTube unboxing, review, and demonstration videos for a canonical product."""
    if settings.rate_limit_enabled:
        client_ip = request.client.host if request.client else "unknown"
        if not inbound_rate_limiter.allow(f"yt:{client_ip}", settings.rate_limit_requests_per_minute):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "code": "rate_limit_exceeded",
                    "message": "Too many video discovery requests. Please retry later.",
                },
            )

    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "product_not_found",
                "message": f"Product '{product_id}' was not found.",
            },
        )

    service = YouTubeVideoService(settings=settings)
    http_client = getattr(request.app.state, "http_client", None)
    return await service.get_product_videos(product, db=db, client=http_client)
