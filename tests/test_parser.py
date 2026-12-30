"""Parser tests against saved HTML fixtures. No network."""

from __future__ import annotations

from pathlib import Path

from catalog_scraper.config import load_config
from catalog_scraper.parser import apply_transform, parse_listing, parse_product


def test_parse_books_listing_page1(fixtures_dir: Path, books_config_path: Path) -> None:
    html = (fixtures_dir / "books_toscrape" / "listing_page1.html").read_text(encoding="utf-8")
    config = load_config(books_config_path)
    items, next_url = parse_listing(html, "https://books.toscrape.com/", config)

    assert len(items) == 20
    first = items[0]
    assert first.get("title") == "A Light in the Attic"
    assert first.get("price") == "£51.77"
    assert "In stock" in first.get("availability")
    assert first.get("rating") == "3"
    assert (
        first.get("url")
        == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    )
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"


def test_parse_books_listing_page2_resolves_relative_urls(
    fixtures_dir: Path, books_config_path: Path
) -> None:
    html = (fixtures_dir / "books_toscrape" / "listing_page2.html").read_text(encoding="utf-8")
    config = load_config(books_config_path)
    items, next_url = parse_listing(
        html, "https://books.toscrape.com/catalogue/page-2.html", config
    )

    assert len(items) == 20
    assert items[0].get("title") == "In Her Wake"
    assert items[0].get("url").startswith("https://books.toscrape.com/catalogue/")
    assert items[0].get("url").endswith("index.html")
    assert next_url == "https://books.toscrape.com/catalogue/page-3.html"


def test_parse_last_listing_page_has_no_next(fixtures_dir: Path, books_config_path: Path) -> None:
    html = (fixtures_dir / "books_toscrape" / "listing_last.html").read_text(encoding="utf-8")
    config = load_config(books_config_path)
    items, next_url = parse_listing(
        html, "https://books.toscrape.com/catalogue/page-50.html", config
    )
    assert len(items) == 20
    assert next_url is None


def test_parse_product_category(fixtures_dir: Path, books_config_path: Path) -> None:
    html = (fixtures_dir / "books_toscrape" / "product.html").read_text(encoding="utf-8")
    config = load_config(books_config_path)
    extra = parse_product(
        html,
        "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html",
        config,
    )
    assert extra["category"] == "Poetry"
    assert "In stock" in extra["availability"]


def test_star_rating_and_price_transforms() -> None:
    assert apply_transform("star-rating Four", "star_rating", "https://example.test/") == "4"
    assert apply_transform("£51.77", "price_amount", "https://example.test/") == "51.77"
    assert (
        apply_transform("catalogue/page-2.html", "absolute_url", "https://books.toscrape.com/")
        == "https://books.toscrape.com/catalogue/page-2.html"
    )
