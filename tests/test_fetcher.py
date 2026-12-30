"""HTTP fetcher retry tests using a mock transport. No network."""

from __future__ import annotations

import httpx
import pytest

from catalog_scraper.config import HttpConfig
from catalog_scraper.fetcher import Fetcher, FetchError


@pytest.mark.asyncio
async def test_retries_then_succeeds() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] < 3:
            return httpx.Response(503, request=request)
        return httpx.Response(200, text="ok", request=request)

    config = HttpConfig(delay_seconds=0, max_retries=3, backoff_base=0, concurrency=1)
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        fetcher = Fetcher(config, client=client)
        text = await fetcher.get_text("https://example.test/catalog/")
    assert text == "ok"
    assert calls["count"] == 3


@pytest.mark.asyncio
async def test_gives_up_after_retries() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, request=request)

    config = HttpConfig(delay_seconds=0, max_retries=1, backoff_base=0, concurrency=1)
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        fetcher = Fetcher(config, client=client)
        with pytest.raises(FetchError, match="Failed to fetch"):
            await fetcher.get_text("https://example.test/catalog/")


@pytest.mark.asyncio
async def test_does_not_retry_client_errors() -> None:
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(404, request=request)

    config = HttpConfig(delay_seconds=0, max_retries=3, backoff_base=0, concurrency=1)
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        fetcher = Fetcher(config, client=client)
        with pytest.raises(FetchError):
            await fetcher.get_text("https://example.test/missing")
    assert calls["count"] == 1
