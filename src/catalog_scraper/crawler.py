"""Catalog crawl orchestration: listing pages, optional product pages, dedupe."""

from __future__ import annotations

import asyncio
import logging

from catalog_scraper.config import ScraperConfig
from catalog_scraper.fetcher import Fetcher, FetchError
from catalog_scraper.models import CatalogItem
from catalog_scraper.parser import parse_listing, parse_product

logger = logging.getLogger(__name__)


def deduplicate(items: list[CatalogItem], key: str) -> list[CatalogItem]:
    seen: set[str] = set()
    unique: list[CatalogItem] = []
    for item in items:
        marker = item.get(key).strip()
        if not marker:
            unique.append(item)
            continue
        if marker in seen:
            continue
        seen.add(marker)
        unique.append(item)
    return unique


class CatalogCrawler:
    def __init__(self, config: ScraperConfig, fetcher: Fetcher) -> None:
        self.config = config
        self.fetcher = fetcher

    async def run(
        self,
        start_url: str | None = None,
        max_pages: int = 1,
        follow_products: bool | None = None,
    ) -> list[CatalogItem]:
        if max_pages < 1:
            raise ValueError("max_pages must be >= 1")

        url = (start_url or self.config.start_url).strip()
        items: list[CatalogItem] = []
        seen_pages: set[str] = set()
        pages_fetched = 0

        while url and pages_fetched < max_pages:
            if url in seen_pages:
                logger.warning("Stopping pagination: already visited %s", url)
                break
            seen_pages.add(url)
            logger.info("Fetching listing page %s/%s: %s", pages_fetched + 1, max_pages, url)
            html = await self.fetcher.get_text(url)
            page_items, next_url = parse_listing(html, url, self.config)
            logger.info("Parsed %s items from %s", len(page_items), url)
            items.extend(page_items)
            pages_fetched += 1
            url = next_url or ""

        items = deduplicate(items, self.config.dedupe_key)
        should_follow = self.config.product.enabled if follow_products is None else follow_products
        if should_follow and self.config.product.fields:
            items = await self._enrich_products(items)
            items = deduplicate(items, self.config.dedupe_key)

        logger.info("Crawl finished: %s unique items", len(items))
        return items

    async def _enrich_products(self, items: list[CatalogItem]) -> list[CatalogItem]:
        url_field = self.config.product.url_field

        async def enrich(item: CatalogItem) -> CatalogItem:
            product_url = item.get(url_field)
            if not product_url:
                return item
            try:
                html = await self.fetcher.get_text(product_url)
            except FetchError as exc:
                logger.warning("Skipping product page %s: %s", product_url, exc)
                return item
            extra = parse_product(html, product_url, self.config)
            return item.merge(extra)

        logger.info("Fetching %s product pages", len(items))
        return list(await asyncio.gather(*[enrich(item) for item in items]))
