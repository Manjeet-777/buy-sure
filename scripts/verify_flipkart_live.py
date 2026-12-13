"""CLI script to verify live Flipkart Affiliate API resolution when credentials are supplied.

Usage:
    cd backend && .venv/bin/python ../scripts/verify_flipkart_live.py "https://www.flipkart.com/...?pid=MOB..."
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.connectors.registry import MarketplaceRegistry  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.services.product_resolver import ProductResolverService  # noqa: E402


async def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: verify_flipkart_live.py <flipkart-https-url>")
        return 2

    url = sys.argv[1]
    settings = get_settings()
    if not settings.flipkart_configured:
        print("FLIPKART_AFFILIATE_ID / FLIPKART_AFFILIATE_TOKEN not configured in .env.")
        return 1

    registry = MarketplaceRegistry(settings=settings)
    service = ProductResolverService(registry=registry)
    result = await service.resolve(url)
    print(json.dumps(result.model_dump(mode="json"), indent=2))
    return 0 if result.resolved else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
