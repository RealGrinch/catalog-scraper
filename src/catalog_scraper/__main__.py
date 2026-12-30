"""Allow ``python -m catalog_scraper``."""

from catalog_scraper.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
