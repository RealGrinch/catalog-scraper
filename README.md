# Сбор каталога товаров в Excel, CSV и SQLite

**Русский** · [English](README.en.md)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![CI](https://github.com/RealGrinch/catalog-scraper/actions/workflows/ci.yml/badge.svg)](https://github.com/RealGrinch/catalog-scraper/actions/workflows/ci.yml)

Скрипт обходит страницы каталога, собирает карточки товаров и сохраняет таблицу в Excel, CSV или SQLite. Нужен, когда цены и характеристики снимают с сайта и отдают готовым файлом.

По умолчанию пример работает с [books.toscrape.com](https://books.toscrape.com): название, цена, наличие, рейтинг, категория и URL. Повторные записи отбрасываются по ключу из конфига.

Демонстрационный проект на тестовых данных. Адаптирую под ваши задачи.

## Возможности

- Асинхронный обход на `httpx` с лимитом параллельных запросов
- Повторные попытки с экспоненциальной паузой, таймауты, User-Agent и пауза между запросами
- Разбор HTML через selectolax и CSS-селекторы из YAML или JSON
- Пагинация по ссылке «next»
- По желанию заходит на страницы товаров за дополнительными полями
- Экспорт в Excel (оформленный заголовок, автофильтр, закреплённая шапка, подбор ширины колонок), CSV и SQLite
- Дедупликация записей
- Python 3.11+, запуск: `python -m catalog_scraper`

## Быстрый старт

Нужен Python 3.11 или новее.

```bash
git clone https://github.com/RealGrinch/catalog-scraper.git
cd catalog-scraper
python -m venv .venv
```

Linux и macOS: `source .venv/bin/activate`

Windows: `.venv\Scripts\activate`

```bash
pip install -e .
python -m catalog_scraper --max-pages 2 --out products.xlsx
```

Формат файла задаётся расширением: `.xlsx`, `.csv`, `.sqlite` или `.db`.

### Разработка и тесты

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

Тесты идут на сохранённых HTML-фикстурах.

## Пример использования

```bash
python -m catalog_scraper --max-pages 2 --out products.csv
python -m catalog_scraper --max-pages 2 --out products.xlsx --also-csv --also-sqlite
python -m catalog_scraper --config configs/books_toscrape.json --no-follow-products
python -m catalog_scraper --help
```

В `examples/` лежат файлы после запуска по books.toscrape.com на 2 страницах каталога (40 уникальных книг):

- [examples/sample_products.xlsx](examples/sample_products.xlsx)
- [examples/sample_products.csv](examples/sample_products.csv)
- [examples/sample_products.sqlite](examples/sample_products.sqlite)

Фрагмент CSV:

| title | price | availability | rating | category | url |
| --- | --- | --- | --- | --- | --- |
| A Light in the Attic | £51.77 | In stock (22 available) | 3 | Poetry | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html |
| Tipping the Velvet | £53.74 | In stock (20 available) | 1 | Historical Fiction | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html |
| Soumission | £50.10 | In stock (20 available) | 1 | Fiction | https://books.toscrape.com/catalogue/soumission_998/index.html |

## Конфигурация

Селекторы и сеть задаются в [`configs/books_toscrape.yaml`](configs/books_toscrape.yaml) (есть [`configs/books_toscrape.json`](configs/books_toscrape.json)). Без `--config` берётся YAML из корня репозитория, иначе конфиг из пакета. CLI переопределяет `--start-url`, `--concurrency` и `--delay`; `--follow-products` и `--no-follow-products` включают или пропускают карточки.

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

Полный файл также задаёт `user_agent` и `backoff_base`. Для другого каталога поменяйте селекторы и стартовый URL.

## Контакты

**Антон Рогачев (Grinch)** · Заказать: [Telegram @The_RealGrinch](https://t.me/The_RealGrinch) · [Почта](mailto:antoxa.rogachev@gmail.com)
