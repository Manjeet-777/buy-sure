"""Tests for strict URL validation, SSRF protection, and marketplace detection."""

import pytest

from app.connectors.registry import MarketplaceRegistry
from app.core.config import Settings
from app.core.security import URLValidationError, validate_product_url
from app.services.url_detector import detect_marketplace_url


@pytest.mark.parametrize(
    ("url", "expected_code"),
    [
        ("https://www.flipkart.com/apple-iphone-15/p/itm6ac6485515ae4?pid=MOBGTAGPAQNVFZZY", "flipkart"),
        ("https://dl.flipkart.com/dl/product/p/itm123?pid=MOB1234567890", "flipkart"),
        ("https://www.amazon.in/dp/B0CHX1W1XY", "amazon_in"),
        ("https://amazon.in/gp/product/B0CHX1W1XY", "amazon_in"),
        ("https://www.myntra.com/shoes/nike/running/24681357/buy", "myntra"),
        ("https://www.meesho.com/cotton-kurta/p/5abcde", "meesho"),
        ("https://www.croma.com/sony-headphones/p/301234", "croma"),
        ("https://www.reliancedigital.in/apple-ipad/p/493838383", "reliance_digital"),
    ],
)
def test_detect_all_six_supported_marketplaces(url: str, expected_code: str) -> None:
    registry = MarketplaceRegistry(settings=Settings(database_url="sqlite:///:memory:"))
    detected = detect_marketplace_url(url, registry)
    assert detected.connector.code == expected_code


@pytest.mark.parametrize(
    ("malicious_url", "expected_error_code"),
    [
        ("", "empty_url"),
        ("   ", "empty_url"),
        ("http://www.flipkart.com/p/itm?pid=MOB12345678", "unsupported_scheme"),
        ("file:///etc/passwd", "unsupported_scheme"),
        ("javascript:alert(1)", "unsupported_scheme"),
        ("https://user:pass@www.flipkart.com/p/itm?pid=MOB12345678", "userinfo_disallowed"),
        ("https://www.flipkart.com:8443/p/itm?pid=MOB12345678", "non_standard_port"),
        ("https://127.0.0.1/dp/B0CHX1W1XY", "ip_literal_disallowed"),
        ("https://169.254.169.254/latest/meta-data", "ip_literal_disallowed"),
        ("https://[::1]/dp/B0CHX1W1XY", "ip_literal_disallowed"),
        ("https://localhost/dp/B0CHX1W1XY", "internal_host_disallowed"),
        ("https://evil-flipkart.com/p/itm?pid=MOB12345678", "domain_not_allowed"),
        ("https://www.flipkart.com.attacker.in/p/itm?pid=MOB12345678", "domain_not_allowed"),
        ("https://amzn.to/3shortlink", "domain_not_allowed"),
        ("https://www.flipkart.com/with space?pid=MOB12345678", "invalid_characters"),
    ],
)
def test_reject_unsafe_or_disallowed_urls(malicious_url: str, expected_error_code: str) -> None:
    registry = MarketplaceRegistry(settings=Settings(database_url="sqlite:///:memory:"))
    with pytest.raises(URLValidationError) as exc_info:
        detect_marketplace_url(malicious_url, registry)
    assert exc_info.value.code == expected_error_code


def test_url_max_length_enforced() -> None:
    oversized = "https://www.flipkart.com/p/itm?" + ("a" * 2050)
    with pytest.raises(URLValidationError) as exc_info:
        validate_product_url(oversized, allowed_domains=["www.flipkart.com"])
    assert exc_info.value.code == "url_too_long"
