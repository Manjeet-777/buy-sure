"""Unit tests for the Flipkart Affiliate Product API connector."""

import httpx
import pytest

from app.connectors.marketplaces.flipkart import FlipkartConnector
from app.core.config import Settings
from app.core.security import validate_product_url
from app.schemas.marketplace import ConnectorStatus
from app.schemas.product import DataSourceType


def _flipkart_sample_payload() -> dict:
    return {
        "productBaseInfoV1": {
            "productId": "MOBHQV9YZGYG64U7",
            "title": "Sample Smartphone 128 GB",
            "productDescription": "6.5-inch OLED display, 5000 mAh battery.",
            "imageUrls": {
                "200x200": "http://img.fkcdn.com/image/sample-200.jpeg",
                "400x400": "http://img.fkcdn.com/image/sample-400.jpeg",
                "default": "http://img.fkcdn.com/image/sample-default.jpeg",
            },
            "maximumRetailPrice": {"amount": 24999.0, "currency": "INR"},
            "flipkartSellingPrice": {"amount": 19999.0, "currency": "INR"},
            "flipkartSpecialPrice": {"amount": 18999.0, "currency": "INR"},
            "productBrand": "TestBrand",
            "inStock": True,
            "codAvailable": True,
            "discountPercentage": 20,
            "offers": ["5% Cashback on Flipkart Axis Bank Card"],
            "categoryPath": "Mobiles & Accessories > Mobiles",
        },
        "categorySpecificInfoV1": {
            "keySpecs": ["8 GB RAM | 128 GB ROM", "5000 mAh Battery"],
        },
    }


@pytest.mark.asyncio
async def test_flipkart_unconfigured_returns_credentials_required() -> None:
    connector = FlipkartConnector(settings=Settings(flipkart_affiliate_id="", flipkart_affiliate_token=""))
    assert connector.get_status() == ConnectorStatus.CREDENTIALS_REQUIRED

    validated = validate_product_url(
        "https://www.flipkart.com/sample-phone/p/itm123456?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    res = await connector.resolve_product(validated)

    assert res.resolved is False
    assert res.status_code == "credentials_required"
    assert res.external_product_id == "MOBHQV9YZGYG64U7"
    assert res.provenance.data_source == DataSourceType.UNAVAILABLE
    assert res.provenance.connector_status == ConnectorStatus.CREDENTIALS_REQUIRED


@pytest.mark.asyncio
async def test_flipkart_missing_pid_returns_missing_product_id() -> None:
    connector = FlipkartConnector(settings=Settings(flipkart_affiliate_id="id", flipkart_affiliate_token="tok"))
    validated = validate_product_url(
        "https://www.flipkart.com/sample-phone/p/itm123456",
        allowed_domains=connector.allowed_domains,
    )
    res = await connector.resolve_product(validated)

    assert res.resolved is False
    assert res.status_code == "missing_product_id"
    assert res.external_product_id == "itm123456"


@pytest.mark.asyncio
async def test_flipkart_live_resolution_with_mock_transport() -> None:
    captured_headers = {}
    captured_url = ""

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal captured_headers, captured_url
        captured_headers = dict(request.headers)
        captured_url = str(request.url)
        return httpx.Response(200, json=_flipkart_sample_payload())

    transport = httpx.MockTransport(handler)
    settings = Settings(
        flipkart_enabled=True,
        flipkart_affiliate_id="aff-123",
        flipkart_affiliate_token="tok-secret",
    )
    connector = FlipkartConnector(settings=settings)
    assert connector.get_status() == ConnectorStatus.LIVE

    validated = validate_product_url(
        "https://www.flipkart.com/sample-phone/p/itm123456?pid=mobhqv9yzgyg64u7",
        allowed_domains=connector.allowed_domains,
    )

    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert captured_url == "https://affiliate-api.flipkart.net/affiliate/1.0/product.json?id=MOBHQV9YZGYG64U7"
    assert captured_headers.get("fk-affiliate-id") == "aff-123"
    assert captured_headers.get("fk-affiliate-token") == "tok-secret"

    assert res.resolved is True
    assert res.status_code == "resolved_live"
    assert res.provenance.data_source == DataSourceType.LIVE_API
    assert res.product is not None
    assert res.product.title == "Sample Smartphone 128 GB"
    assert res.product.brand == "TestBrand"
    assert str(res.product.price.selling_price) == "19999.00"
    assert str(res.product.price.special_price) == "18999.00"
    assert str(res.product.price.mrp) == "24999.00"
    assert res.product.image_urls[0].startswith("https://img.fkcdn.com/")
    assert res.product.key_specs == ["8 GB RAM | 128 GB ROM", "5000 mAh Battery"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("http_status", "expected_status_code"),
    [
        (401, "upstream_unauthorized"),
        (403, "upstream_unauthorized"),
        (404, "product_not_found"),
        (429, "rate_limited"),
        (503, "upstream_error"),
    ],
)
async def test_flipkart_upstream_error_mapping(http_status: int, expected_status_code: str) -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(http_status, json={"error": "err"}))
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-123", flipkart_affiliate_token="tok-secret")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/sample/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is False
    assert res.status_code == expected_status_code


@pytest.mark.asyncio
async def test_flipkart_partial_metadata_preserves_nulls_and_parses_discount_string() -> None:
    payload = {
        "productBaseInfoV1": {
            "productId": "MOBPARTIAL0001",
            "title": None,
            "productBrand": None,
            "flipkartSellingPrice": {"amount": 12999, "currency": "INR"},
            "discountPercentage": "15%",
            "inStock": None,
        }
    }
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, json=payload))
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-123", flipkart_affiliate_token="tok-secret")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/sample/p/itm1?pid=MOBPARTIAL0001",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is True
    assert res.product is not None
    assert res.product.title is None
    assert res.product.brand is None
    assert res.product.in_stock is None
    assert res.product.price is not None
    assert res.product.price.discount_percentage == 15.0


@pytest.mark.asyncio
async def test_flipkart_timeout_returns_upstream_timeout() -> None:
    def _timeout(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    transport = httpx.MockTransport(_timeout)
    connector = FlipkartConnector(
        settings=Settings(flipkart_enabled=True, flipkart_affiliate_id="aff-123", flipkart_affiliate_token="tok-secret")
    )
    validated = validate_product_url(
        "https://www.flipkart.com/sample/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    async with httpx.AsyncClient(base_url="https://affiliate-api.flipkart.net", transport=transport) as client:
        res = await connector.resolve_product(validated, client=client)

    assert res.resolved is False
    assert res.status_code == "upstream_timeout"


@pytest.mark.asyncio
async def test_flipkart_invalid_base_url_returns_upstream_configuration_error() -> None:
    connector = FlipkartConnector(
        settings=Settings(
            flipkart_enabled=True,
            flipkart_affiliate_id="aff-123",
            flipkart_affiliate_token="tok-secret",
            flipkart_api_base_url="http://127.0.0.1:8080",
        )
    )
    validated = validate_product_url(
        "https://www.flipkart.com/sample/p/itm1?pid=MOBHQV9YZGYG64U7",
        allowed_domains=connector.allowed_domains,
    )
    res = await connector.resolve_product(validated)
    assert res.resolved is False
    assert res.status_code == "upstream_configuration_error"
