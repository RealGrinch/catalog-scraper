"""Command-line interface for the catalog scraper."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from catalog_scraper import __version__
from catalog_scraper.config import ConfigError, default_config_path, load_config
from catalog_scraper.crawler import CatalogCrawler
from catalog_scraper.export import ExportError, export_items, infer_format
from catalog_scraper.fetcher import Fetcher
from catalog_scraper.logging_setup import configure_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="catalog_scraper",
        description="Demo catalog scraper: crawl product listings and export the results.",
    )
    parser.add_argument(
        "--start-url",
        help="Listing URL to start from (overrides the config start_url).",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=1,
        help="Maximum number of listing pages to crawl (default: 1).",
    )
    parser.add_argument(
        "--out",
        default="products.xlsx",
        help="Output file path. Format is inferred from .xlsx, .csv, .sqlite, or .db.",
    )
    parser.add_argument(
        "--config",
        default=str(default_config_path()),
        help="Path to a YAML or JSON selector config.",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        help="Override the concurrent request limit from the config.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        help="Override the polite delay between requests, in seconds.",
    )
    parser.add_argument(
        "--follow-products",
        dest="follow_products",
        action="store_true",
        default=None,
        help="Visit product pages even if the config disables them.",
    )
    parser.add_argument(
        "--no-follow-products",
        dest="follow_products",
        action="store_false",
        help="Skip product detail pages.",
    )
    parser.add_argument(
        "--also-csv",
        action="store_true",
        help="Also write a CSV file next to --out.",
    )
    parser.add_argument(
        "--also-sqlite",
        action="store_true",
        help="Also write a SQLite database next to --out.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level)

    if args.max_pages < 1:
        parser.error("--max-pages must be >= 1")

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        logger.error("%s", exc)
        return 2

    if args.concurrency is not None:
        if args.concurrency < 1:
            parser.error("--concurrency must be >= 1")
        config.http.concurrency = args.concurrency
    if args.delay is not None:
        if args.delay < 0:
            parser.error("--delay must be >= 0")
        config.http.delay_seconds = args.delay

    start_url = args.start_url or config.start_url
    output = Path(args.out)

    try:
        items = asyncio.run(
            _crawl(
                config=config,
                start_url=start_url,
                max_pages=args.max_pages,
                follow_products=args.follow_products,
            )
        )
        written = _write_outputs(items, output, config.export_columns(), args)
    except (ExportError, OSError) as exc:
        logger.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logger.error("Interrupted")
        return 130

    logger.info("Wrote %s items to %s", len(items), ", ".join(str(path) for path in written))
    return 0


async def _crawl(config, start_url: str, max_pages: int, follow_products: bool | None):
    async with Fetcher(config.http) as fetcher:
        crawler = CatalogCrawler(config, fetcher)
        return await crawler.run(
            start_url=start_url,
            max_pages=max_pages,
            follow_products=follow_products,
        )


def _write_outputs(items, output: Path, columns: list[str], args: argparse.Namespace) -> list[Path]:
    written = [export_items(items, output, columns)]
    stem_path = output.with_suffix("")
    primary = infer_format(output)
    if args.also_csv and primary != "csv":
        written.append(export_items(items, stem_path.with_suffix(".csv"), columns, fmt="csv"))
    if args.also_sqlite and primary != "sqlite":
        written.append(export_items(items, stem_path.with_suffix(".sqlite"), columns, fmt="sqlite"))
    return written


if __name__ == "__main__":
    sys.exit(main())
