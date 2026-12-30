# Catalog Scraper — Демо-проект

Демо-проект для портфолио: асинхронный сборщик товарных каталогов на Python.
Показывает полный рабочий цикл: вежливый обход страниц, разбор HTML по CSS-селекторам,
пагинацию, повторные попытки и выгрузку в Excel, CSV и SQLite.

Автор: **Anton Rogachev**

> Это учебный демо-проект. Пример по умолчанию работает с публичной песочницей
> [books.toscrape.com](https://books.toscrape.com), которую можно свободно парсить.

## Что делает

Скрипт открывает стартовую страницу каталога, собирает карточки товаров, переходит
по пагинации и при необходимости заходит на страницы товаров за дополнительными полями.
Результат сохраняется в выбранный файл. Повторные URL отбрасываются.

Для books.toscrape.com собираются поля: название, цена, наличие, рейтинг, категория и URL.

## Возможности

- Python 3.11+, пакет `src/catalog_scraper`, запуск через `python -m catalog_scraper`
- Асинхронный обход на `httpx` с ограничением параллелизма
- Повторные попытки с экспоненциальной паузой, таймауты, User-Agent и вежливые задержки
- Разбор HTML через selectolax и CSS-селекторы из YAML или JSON
- Пагинация по ссылке «next»
- Опциональный обход карточек товаров
- Экспорт в Excel (оформленный заголовок, автофильтр, подбор ширины колонок), CSV и SQLite
- Дедупликация записей
- Тесты на сохранённых HTML-фикстурах без сети, Ruff и GitHub Actions

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

python -m catalog_scraper \
  --start-url https://books.toscrape.com/ \
  --max-pages 2 \
  --out products.xlsx
```

Полезные флаги:

```bash
python -m catalog_scraper --max-pages 2 --out products.csv
python -m catalog_scraper --max-pages 2 --out products.xlsx --also-csv --also-sqlite
python -m catalog_scraper --config configs/books_toscrape.json --no-follow-products
python -m catalog_scraper --help
```

Проверка качества:

```bash
ruff check .
ruff format --check .
pytest
```

## Пример конфигурации

Селекторы и сетевые параметры задаются в `configs/books_toscrape.yaml`
(есть также JSON-вариант `configs/books_toscrape.json`):

```yaml
name: books.toscrape.com
start_url: https://books.toscrape.com/
dedupe_key: url

http:
  user_agent: "CatalogScraper/1.0 (demo; educational scraping sandbox)"
  timeout_seconds: 20
  concurrency: 4
  delay_seconds: 0.25
  max_retries: 3
  backoff_base: 0.5

listing:
  item: article.product_pod
  fields:
    title:
      selector: h3 a
      attribute: title
    price:
      selector: p.price_color
    url:
      selector: h3 a
      attribute: href
      transform: absolute_url
  pagination:
    next: li.next a
    attribute: href

product:
  enabled: true
  url_field: url
  fields:
    category:
      selector: ul.breadcrumb li a
      match: last
```

Чтобы адаптировать сборщик к другому каталогу, достаточно поменять селекторы и стартовый URL.

## Пример результата

Файлы в `examples/` получены реальным запуском по books.toscrape.com на 2 страницах каталога
(40 уникальных книг):

- `examples/sample_products.xlsx`
- `examples/sample_products.csv`
- `examples/sample_products.sqlite`

Фрагмент CSV:

| title | price | availability | rating | category | url |
| --- | --- | --- | --- | --- | --- |
| A Light in the Attic | £51.77 | In stock (22 available) | 3 | Poetry | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html |
| Tipping the Velvet | £53.74 | In stock (20 available) | 1 | Historical Fiction | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html |
| Soumission | £50.10 | In stock (20 available) | 1 | Fiction | https://books.toscrape.com/catalogue/soumission_998/index.html |
| Sharp Objects | £47.82 | In stock (20 available) | 4 | Mystery | https://books.toscrape.com/catalogue/sharp-objects_997/index.html |
| Sapiens: A Brief History of Humankind | £54.23 | In stock (20 available) | 5 | History | https://books.toscrape.com/catalogue/sapiens-a-brief-history-of-humankind_996/index.html |

## Структура проекта

```text
.
├── configs/                      # YAML/JSON конфиги селекторов
├── examples/                     # пример выгрузки после реального запуска
├── src/catalog_scraper/          # пакет приложения
│   ├── cli.py                    # CLI
│   ├── config.py                 # загрузка YAML/JSON
│   ├── crawler.py                # обход каталога и дедупликация
│   ├── fetcher.py                # httpx, лимиты, retry, задержки
│   ├── parser.py                 # CSS-селекторы и преобразования
│   ├── export.py                 # Excel / CSV / SQLite
│   └── configs/                  # конфиг по умолчанию внутри пакета
├── tests/                        # pytest и HTML-фикстуры
├── .github/workflows/ci.yml      # Ruff + pytest
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Лицензия

MIT. См. файл [LICENSE](LICENSE).

---

# Catalog Scraper — Demo project

Portfolio demo: an async Python scraper for product catalogs. It covers a full working
flow: polite crawling, HTML parsing with CSS selectors, pagination, retries, and export
to Excel, CSV, and SQLite.

Author: **Anton Rogachev**

> This is a demo project. The default example targets the public sandbox
> [books.toscrape.com](https://books.toscrape.com), which is intended for scraping practice.

## What it does

The CLI opens a catalog listing, extracts product cards, follows pagination, and optionally
visits product pages for extra fields. Results are written to the requested file. Duplicate
URLs are removed.

For books.toscrape.com the scraper collects title, price, availability, rating, category, and URL.

## Features

- Python 3.11+, `src/catalog_scraper` layout, `python -m catalog_scraper` entry point
- Async crawling with `httpx` and a concurrency limit
- Retries with backoff, timeouts, User-Agent, and polite delays
- HTML parsing with selectolax and CSS selectors from YAML or JSON
- Pagination support
- Optional product-page enrichment
- Export to Excel (styled header, autofilter, column autofit), CSV, and SQLite
- Record deduplication
- Pytest suite on saved HTML fixtures (no network), Ruff, and GitHub Actions

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

python -m catalog_scraper \
  --start-url https://books.toscrape.com/ \
  --max-pages 2 \
  --out products.xlsx
```

Useful flags:

```bash
python -m catalog_scraper --max-pages 2 --out products.csv
python -m catalog_scraper --max-pages 2 --out products.xlsx --also-csv --also-sqlite
python -m catalog_scraper --config configs/books_toscrape.json --no-follow-products
python -m catalog_scraper --help
```

Quality checks:

```bash
ruff check .
ruff format --check .
pytest
```

## Config example

Selectors and HTTP settings live in `configs/books_toscrape.yaml`
(a JSON copy is available at `configs/books_toscrape.json`):

```yaml
name: books.toscrape.com
start_url: https://books.toscrape.com/
dedupe_key: url

http:
  user_agent: "CatalogScraper/1.0 (demo; educational scraping sandbox)"
  timeout_seconds: 20
  concurrency: 4
  delay_seconds: 0.25
  max_retries: 3
  backoff_base: 0.5

listing:
  item: article.product_pod
  fields:
    title:
      selector: h3 a
      attribute: title
    price:
      selector: p.price_color
    url:
      selector: h3 a
      attribute: href
      transform: absolute_url
  pagination:
    next: li.next a
    attribute: href

product:
  enabled: true
  url_field: url
  fields:
    category:
      selector: ul.breadcrumb li a
      match: last
```

To target another catalog, change the selectors and the start URL.

## Sample output

Files in `examples/` were generated by a real run against books.toscrape.com for 2 listing
pages (40 unique books):

- `examples/sample_products.xlsx`
- `examples/sample_products.csv`
- `examples/sample_products.sqlite`

CSV excerpt:

| title | price | availability | rating | category | url |
| --- | --- | --- | --- | --- | --- |
| A Light in the Attic | £51.77 | In stock (22 available) | 3 | Poetry | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html |
| Tipping the Velvet | £53.74 | In stock (20 available) | 1 | Historical Fiction | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html |
| Soumission | £50.10 | In stock (20 available) | 1 | Fiction | https://books.toscrape.com/catalogue/soumission_998/index.html |
| Sharp Objects | £47.82 | In stock (20 available) | 4 | Mystery | https://books.toscrape.com/catalogue/sharp-objects_997/index.html |
| Sapiens: A Brief History of Humankind | £54.23 | In stock (20 available) | 5 | History | https://books.toscrape.com/catalogue/sapiens-a-brief-history-of-humankind_996/index.html |

## Project structure

```text
.
├── configs/                      # YAML/JSON selector configs
├── examples/                     # sample export from a real run
├── src/catalog_scraper/          # application package
│   ├── cli.py                    # CLI
│   ├── config.py                 # YAML/JSON loading
│   ├── crawler.py                # catalog crawl and deduplication
│   ├── fetcher.py                # httpx, limits, retries, delays
│   ├── parser.py                 # CSS selectors and transforms
│   ├── export.py                 # Excel / CSV / SQLite
│   └── configs/                  # bundled default config
├── tests/                        # pytest and HTML fixtures
├── .github/workflows/ci.yml      # Ruff + pytest
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## License

MIT. See [LICENSE](LICENSE).
