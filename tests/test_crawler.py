"""Crawler tests with saved mini-catalog fixtures. No network."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from catalog_scraper.config import load_config
from catalog_scraper.crawler import CatalogCrawler
from catalog_scraper.fetcher import Fetcher

MINI_DIR = Path(__file__).parent / "fixtures" / "mini_catalog"
ROUTES = {
    "/catalog/": "page1.html",
    "/catalog/page-2.html": "page2.html",
    "/catalog/alpha.html": "alpha.html",
    "/catalog/beta.html": "beta.html",
    "/catalog/gamma.html": "gamma.html",
}


def _handler(request: httpx.Request) -> httpx.Response:
    filename = ROUTES.get(request.url.path)
    if filename is None:
        return httpx.Response(404, request=request)
    html = (MINI_DIR / filename).read_text(encoding="utf-8")
    return httpx.Response(200, text=html, request=request)


@pytest.mark.asyncio
async def test_crawler_paginates_enriches_and_deduplicates(mini_config_path: Path) -> None:
    config = load_config(mini_config_path)
    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://example.test") as client:
        fetcher = Fetcher(config.http, client=client)
        crawler = CatalogCrawler(config, fetcher)
        items = await crawler.run(max_pages=2)

    titles = [item.get("title") for item in items]
    assert titles == ["Alpha Book", "Beta Book", "Gamma Book"]
    by_title = {item.get("title"): item for item in items}
    assert by_title["Alpha Book"].get("category") == "Poetry"
    assert by_title["Beta Book"].get("category") == "Fiction"
    assert by_title["Gamma Book"].get("category") == "History"
    assert by_title["Alpha Book"].get("url") == "https://example.test/catalog/alpha.html"


@pytest.mark.asyncio
async def test_crawler_respects_max_pages(mini_config_path: Path) -> None:
    config = load_config(mini_config_path)
    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        fetcher = Fetcher(config.http, client=client)
        crawler = CatalogCrawler(config, fetcher)
        items = await crawler.run(max_pages=1, follow_products=False)

    assert [item.get("title") for item in items] == ["Alpha Book", "Beta Book"]
    assert items[0].get("category") == ""
