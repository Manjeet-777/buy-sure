"""Tests for Amazon India Creators API preparation."""

import pytest

from app.connectors.marketplaces.amazon_in import AmazonIndiaConnector
from app.core.config import Settings
from app.core.security import validate_product_url
from app.schemas.marketplace import ConnectorStatus


@pytest.mark.parametrize(
    ("url", "expected_asin"),
    [
        ("https://www.amazon.in/dp/B0CHX1W1XY", "B0CHX1W1XY"),
        ("https://www.amazon.in/Apple-iPhone-15/dp/b0chx1w1xy/ref=sr_1_1", "B0CHX1W1XY"),
        ("https://amazon.in/gp/product/B09G9BL5CP", "B09G9BL5CP"),
        ("https://m.amazon.in/gp/aw/d/B08N5WRWNW", "B08N5WRWNW"),
    ],
)
def test_amazon_asin_extraction(url: str, expected_asin: str) -> None:
    connector = AmazonIndiaConnector(settings=Settings())
    validated = validate_product_url(url, allowed_domains=connector.allowed_domains)
    assert connector.extract_product_id(validated) == expected_asin


def test_amazon_creators_api_payload_uses_lowercamelcase() -> None:
    connector = AmazonIndiaConnector(
        settings=Settings(amazon_partner_tag="buysure-21", amazon_marketplace_host="www.amazon.in")
    )
    payload = connector.build_creators_get_items_payload("b0chx1w1xy")
    assert payload["itemIds"] == ["B0CHX1W1XY"]
    assert payload["itemIdType"] == "ASIN"
    assert payload["partnerTag"] == "buysure-21"
    assert payload["marketplace"] == "www.amazon.in"
    assert "offersV2.listings.price" in payload["resources"]


@pytest.mark.asyncio
async def test_amazon_connector_returns_honest_credentials_required() -> None:
    connector = AmazonIndiaConnector(settings=Settings())
    assert connector.get_status() == ConnectorStatus.CREDENTIALS_REQUIRED

    validated = validate_product_url("https://www.amazon.in/dp/B0CHX1W1XY", allowed_domains=connector.allowed_domains)
    res = await connector.resolve_product(validated)

    assert res.resolved is False
    assert res.status_code == "credentials_required"
    assert res.external_product_id == "B0CHX1W1XY"
