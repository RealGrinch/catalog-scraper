"""Export and deduplication tests."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from openpyxl import load_workbook

from catalog_scraper.crawler import deduplicate
from catalog_scraper.export import export_items, write_csv, write_sqlite, write_xlsx
from catalog_scraper.models import CatalogItem

COLUMNS = ["title", "price", "availability", "rating", "category", "url"]


def _sample_items() -> list[CatalogItem]:
    return [
        CatalogItem(
            fields={
                "title": "Alpha Book",
                "price": "£10.00",
                "availability": "In stock",
                "rating": "3",
                "category": "Poetry",
                "url": "https://example.test/alpha.html",
            }
        ),
        CatalogItem(
            fields={
                "title": "Beta Book",
                "price": "£12.50",
                "availability": "In stock",
                "rating": "1",
                "category": "Fiction",
                "url": "https://example.test/beta.html",
            }
        ),
    ]


def test_deduplicate_keeps_first_url() -> None:
    items = _sample_items()
    duplicate = CatalogItem(fields={**items[0].fields, "title": "Alpha Copy"})
    unique = deduplicate([*items, duplicate], key="url")
    assert [item.get("title") for item in unique] == ["Alpha Book", "Beta Book"]


def test_write_csv(tmp_path: Path) -> None:
    path = tmp_path / "products.csv"
    write_csv(_sample_items(), path, COLUMNS)
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == COLUMNS
    assert rows[1][0] == "Alpha Book"
    assert len(rows) == 3


def test_write_xlsx_has_formatted_header(tmp_path: Path) -> None:
    path = tmp_path / "products.xlsx"
    write_xlsx(_sample_items(), path, COLUMNS)
    workbook = load_workbook(path)
    sheet = workbook.active
    assert sheet["A1"].value == "title"
    assert sheet["A1"].font.bold is True
    assert sheet["A1"].font.color.rgb in {"00FFFFFF", "FFFFFF"}
    assert sheet.freeze_panes == "A2"
    assert sheet.column_dimensions["A"].width >= 10
    assert sheet["A2"].value == "Alpha Book"
    assert sheet.max_row == 3


def test_write_sqlite_unique_url(tmp_path: Path) -> None:
    path = tmp_path / "products.sqlite"
    write_sqlite(_sample_items(), path, COLUMNS)
    with sqlite3.connect(path) as connection:
        rows = connection.execute("SELECT title, url FROM products ORDER BY title").fetchall()
    assert rows == [
        ("Alpha Book", "https://example.test/alpha.html"),
        ("Beta Book", "https://example.test/beta.html"),
    ]


def test_export_items_infers_csv(tmp_path: Path) -> None:
    path = tmp_path / "out.csv"
    export_items(_sample_items(), path, COLUMNS)
    assert path.is_file()
