"""CLI argument parsing and error handling. No network."""

from __future__ import annotations

from pathlib import Path

from catalog_scraper.cli import build_parser, main


def test_parser_defaults() -> None:
    parser = build_parser()
    args = parser.parse_args([])
    assert args.max_pages == 1
    assert args.out == "products.xlsx"
    assert args.start_url is None


def test_parser_accepts_required_flags() -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "--start-url",
            "https://books.toscrape.com/",
            "--max-pages",
            "2",
            "--out",
            "products.xlsx",
        ]
    )
    assert args.start_url == "https://books.toscrape.com/"
    assert args.max_pages == 2
    assert args.out == "products.xlsx"


def test_main_returns_error_for_missing_config(tmp_path: Path) -> None:
    code = main(["--config", str(tmp_path / "missing.yaml"), "--out", str(tmp_path / "out.csv")])
    assert code == 2
