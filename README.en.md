# Collect a product catalog into Excel, CSV, and SQLite

[Русский](README.md) · **English**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![CI](https://github.com/RealGrinch/catalog-scraper/actions/workflows/ci.yml/badge.svg)](https://github.com/RealGrinch/catalog-scraper/actions/workflows/ci.yml)

The script walks catalog pages, collects product cards, and writes a table to Excel, CSV, or SQLite. Use it when prices and attributes need to come off a site as a ready file.

The default example targets [books.toscrape.com](https://books.toscrape.com): title, price, availability, rating, category, and URL. Duplicate records are dropped by the config key.

Demo project with sample data. I can adapt it to your workflow.

## Features

- Async crawling with `httpx` and a concurrent request limit
- Retries with exponential backoff, timeouts, User-Agent, and a delay between requests
- HTML parsing with selectolax and CSS selectors from YAML or JSON
- Pagination via the “next” link
- Optional visit of product pages for extra fields
- Export to Excel (styled header, autofilter, frozen header row, column autofit), CSV, and SQLite
- Record deduplication
- Python 3.11+, launched with `python -m catalog_scraper`

## Quick start

Python 3.11 or newer is required.

```bash
git clone https://github.com/RealGrinch/catalog-scraper.git
cd catalog-scraper
python -m venv .venv
```

Linux and macOS: `source .venv/bin/activate`

Windows: `.venv\Scripts\activate`

```bash
pip install -e .
python -m catalog_scraper --max-pages 2 --out products.xlsx
```

The output format follows the file extension: `.xlsx`, `.csv`, `.sqlite`, or `.db`.

### Development and tests

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

Tests run on saved HTML fixtures.

## Usage example

```bash
python -m catalog_scraper --max-pages 2 --out products.csv
python -m catalog_scraper --max-pages 2 --out products.xlsx --also-csv --also-sqlite
python -m catalog_scraper --config configs/books_toscrape.json --no-follow-products
python -m catalog_scraper --help
```

Files in `examples/` come from a run against books.toscrape.com for 2 listing pages (40 unique books):

- [examples/sample_products.xlsx](examples/sample_products.xlsx)
- [examples/sample_products.csv](examples/sample_products.csv)
- [examples/sample_products.sqlite](examples/sample_products.sqlite)

CSV excerpt:

| title | price | availability | rating | category | url |
| --- | --- | --- | --- | --- | --- |
| A Light in the Attic | £51.77 | In stock (22 available) | 3 | Poetry | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html |
| Tipping the Velvet | £53.74 | In stock (20 available) | 1 | Historical Fiction | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html |
| Soumission | £50.10 | In stock (20 available) | 1 | Fiction | https://books.toscrape.com/catalogue/soumission_998/index.html |

## Configuration

Selectors and HTTP settings live in [`configs/books_toscrape.yaml`](configs/books_toscrape.yaml) (JSON copy: [`configs/books_toscrape.json`](configs/books_toscrape.json)). Without `--config`, the repository-root YAML is used, otherwise the config bundled with the package. The CLI can override `--start-url`, `--concurrency`, and `--delay`; `--follow-products` and `--no-follow-products` enable or skip product pages.

```yaml
name: books.toscrape.com
start_url: https://books.toscrape.com/
dedupe_key: url
http:
  timeout_seconds: 20
  concurrency: 4
  delay_seconds: 0.25
  max_retries: 3
listing:
  item: article.product_pod
  fields:
    title: { selector: h3 a, attribute: title }
    price: { selector: p.price_color, transform: collapse_whitespace }
    availability: { selector: p.instock.availability, transform: collapse_whitespace }
    rating: { selector: p.star-rating, attribute: class, transform: star_rating }
    url: { selector: h3 a, attribute: href, transform: absolute_url }
  pagination: { next: li.next a, attribute: href }
product:
  enabled: true
  url_field: url
  fields:
    category: { selector: ul.breadcrumb li a, match: last, transform: collapse_whitespace }
    availability: { selector: p.instock.availability, transform: collapse_whitespace }
export:
  columns: [title, price, availability, rating, category, url]
```

The full file also sets `user_agent` and `backoff_base`. To target another catalog, change the selectors and the start URL.

## Contacts

**Anton Rogachev (Grinch)** · Hire me: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Email](mailto:antoxa.rogachev@gmail.com)
