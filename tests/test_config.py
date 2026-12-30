"""Configuration loading tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from catalog_scraper.config import ConfigError, load_config, parse_config_dict


def test_load_yaml_config(books_config_path: Path) -> None:
    config = load_config(books_config_path)
    assert config.start_url == "https://books.toscrape.com/"
    assert config.listing.item == "article.product_pod"
    assert "title" in config.listing.fields
    assert config.listing.pagination is not None
    assert config.product.enabled is True
    assert config.export_columns()[0] == "title"


def test_load_json_config() -> None:
    config = load_config("configs/books_toscrape.json")
    assert config.name == "books.toscrape.com"
    assert config.http.concurrency == 4
    assert config.product.fields["category"].match == "last"


def test_missing_config_raises(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "missing.yaml")


def test_invalid_transform_raises() -> None:
    data = {
        "start_url": "https://example.test/",
        "listing": {
            "item": "article",
            "fields": {"title": {"selector": "h1", "transform": "explode"}},
        },
    }
    with pytest.raises(ConfigError, match="not supported"):
        parse_config_dict(data)


def test_missing_listing_fields_raises() -> None:
    with pytest.raises(ConfigError, match="listing"):
        parse_config_dict({"start_url": "https://example.test/"})
