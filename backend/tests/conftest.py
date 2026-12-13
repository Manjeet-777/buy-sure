"""Global pytest isolation: decouple from local .env, reset rate limiters, and block real network calls."""

from __future__ import annotations

import httpx
import pytest

from app.core.config import Settings, get_settings
from app.core.rate_limit import inbound_rate_limiter, outbound_rate_limiter


@pytest.fixture(autouse=True)
def _isolate_settings_from_local_env(monkeypatch: pytest.MonkeyPatch):
    """Ensure tests never load developer .env files or leak cached Settings across tests."""
    get_settings.cache_clear()
    original_env_file = Settings.model_config.get("env_file")
    Settings.model_config["env_file"] = None
    inbound_rate_limiter.reset()
    outbound_rate_limiter.reset()
    try:
        yield
    finally:
        Settings.model_config["env_file"] = original_env_file
        get_settings.cache_clear()
        inbound_rate_limiter.reset()
        outbound_rate_limiter.reset()


@pytest.fixture(autouse=True)
def _block_real_external_network(monkeypatch: pytest.MonkeyPatch):
    """Block any accidental real external HTTP calls; require MockTransport in tests."""
    orig_async_send = httpx.AsyncClient.send
    orig_sync_send = httpx.Client.send

    async def _guarded_async_send(self: httpx.AsyncClient, request: httpx.Request, **kwargs):
        if isinstance(self._transport, httpx.AsyncHTTPTransport):
            raise RuntimeError(f"Blocked real external network request to {request.url.host} in tests.")
        return await orig_async_send(self, request, **kwargs)

    def _guarded_sync_send(self: httpx.Client, request: httpx.Request, **kwargs):
        if isinstance(self._transport, httpx.HTTPTransport):
            raise RuntimeError(f"Blocked real external network request to {request.url.host} in tests.")
        return orig_sync_send(self, request, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "send", _guarded_async_send)
    monkeypatch.setattr(httpx.Client, "send", _guarded_sync_send)
