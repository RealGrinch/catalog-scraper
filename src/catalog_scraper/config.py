"""Load and validate YAML/JSON scraper configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PACKAGE_DIR = Path(__file__).resolve().parent
BUNDLED_CONFIG = PACKAGE_DIR / "configs" / "books_toscrape.yaml"
REPO_CONFIG = Path("configs") / "books_toscrape.yaml"

ALLOWED_TRANSFORMS = {
    "",
    "strip",
    "collapse_whitespace",
    "star_rating",
    "absolute_url",
    "lowercase",
    "price_amount",
}
ALLOWED_MATCH = {"first", "last"}


class ConfigError(ValueError):
    """Raised when a scraper config file is missing or invalid."""


@dataclass(slots=True)
class FieldSelector:
    selector: str
    attribute: str | None = None
    transform: str = ""
    match: str = "first"
    default: str = ""


@dataclass(slots=True)
class PaginationConfig:
    next_selector: str
    attribute: str = "href"


@dataclass(slots=True)
class ListingConfig:
    item: str
    fields: dict[str, FieldSelector]
    pagination: PaginationConfig | None = None


@dataclass(slots=True)
class ProductConfig:
    enabled: bool = False
    url_field: str = "url"
    fields: dict[str, FieldSelector] = field(default_factory=dict)


@dataclass(slots=True)
class HttpConfig:
    user_agent: str = "CatalogScraper/1.0 (demo)"
    timeout_seconds: float = 20.0
    concurrency: int = 4
    delay_seconds: float = 0.25
    max_retries: int = 3
    backoff_base: float = 0.5


@dataclass(slots=True)
class ExportConfig:
    columns: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ScraperConfig:
    name: str
    start_url: str
    listing: ListingConfig
    product: ProductConfig
    http: HttpConfig
    export: ExportConfig
    dedupe_key: str = "url"
    source_path: Path | None = None

    def export_columns(self) -> list[str]:
        if self.export.columns:
            return list(self.export.columns)
        columns = list(self.listing.fields)
        for name in self.product.fields:
            if name not in columns:
                columns.append(name)
        return columns


def default_config_path() -> Path:
    if REPO_CONFIG.is_file():
        return REPO_CONFIG
    return BUNDLED_CONFIG


def load_config(path: str | Path | None = None) -> ScraperConfig:
    config_path = Path(path) if path else default_config_path()
    if not config_path.is_file():
        raise ConfigError(f"Config file not found: {config_path}")

    raw_text = config_path.read_text(encoding="utf-8")
    suffix = config_path.suffix.lower()
    try:
        if suffix == ".json":
            data = json.loads(raw_text)
        elif suffix in {".yaml", ".yml"}:
            data = yaml.safe_load(raw_text)
        else:
            raise ConfigError(f"Unsupported config format '{suffix}'. Use .yaml, .yml, or .json.")
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise ConfigError(f"Failed to parse config {config_path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ConfigError("Config root must be a mapping.")
    return parse_config_dict(data, source_path=config_path)


def parse_config_dict(data: dict[str, Any], source_path: Path | None = None) -> ScraperConfig:
    listing_raw = _require_mapping(data, "listing")
    item_selector = _require_str(listing_raw, "item")
    fields = _parse_fields(_require_mapping(listing_raw, "fields"), context="listing.fields")
    pagination = _parse_pagination(listing_raw.get("pagination"))

    product_raw = data.get("product") or {}
    if not isinstance(product_raw, dict):
        raise ConfigError("product must be a mapping.")
    product_fields = _parse_fields(product_raw.get("fields") or {}, context="product.fields")
    product = ProductConfig(
        enabled=bool(product_raw.get("enabled", bool(product_fields))),
        url_field=str(product_raw.get("url_field") or "url"),
        fields=product_fields,
    )

    http_raw = data.get("http") or {}
    if not isinstance(http_raw, dict):
        raise ConfigError("http must be a mapping.")
    http = HttpConfig(
        user_agent=str(http_raw.get("user_agent") or HttpConfig.user_agent),
        timeout_seconds=_positive_float(
            http_raw.get("timeout_seconds"), HttpConfig.timeout_seconds, "timeout"
        ),
        concurrency=_positive_int(
            http_raw.get("concurrency"), HttpConfig.concurrency, "concurrency"
        ),
        delay_seconds=_non_negative_float(
            http_raw.get("delay_seconds"), HttpConfig.delay_seconds, "delay_seconds"
        ),
        max_retries=_non_negative_int(
            http_raw.get("max_retries"), HttpConfig.max_retries, "max_retries"
        ),
        backoff_base=_non_negative_float(
            http_raw.get("backoff_base"), HttpConfig.backoff_base, "backoff_base"
        ),
    )

    export_raw = data.get("export") or {}
    if not isinstance(export_raw, dict):
        raise ConfigError("export must be a mapping.")
    columns_raw = export_raw.get("columns") or []
    if columns_raw and not isinstance(columns_raw, list):
        raise ConfigError("export.columns must be a list of field names.")
    columns = [str(column) for column in columns_raw]

    start_url = str(data.get("start_url") or "").strip()
    if not start_url:
        raise ConfigError("start_url is required.")

    return ScraperConfig(
        name=str(data.get("name") or "catalog"),
        start_url=start_url,
        listing=ListingConfig(item=item_selector, fields=fields, pagination=pagination),
        product=product,
        http=http,
        export=ExportConfig(columns=columns),
        dedupe_key=str(data.get("dedupe_key") or "url"),
        source_path=source_path,
    )


def _parse_fields(raw: Any, context: str) -> dict[str, FieldSelector]:
    if not isinstance(raw, dict) or not raw:
        if context.startswith("listing"):
            raise ConfigError(f"{context} must be a non-empty mapping.")
        return {}
    fields: dict[str, FieldSelector] = {}
    for name, spec in raw.items():
        fields[str(name)] = _parse_field_selector(spec, field_name=str(name), context=context)
    return fields


def _parse_field_selector(spec: Any, field_name: str, context: str) -> FieldSelector:
    if isinstance(spec, str):
        return FieldSelector(selector=spec)
    if not isinstance(spec, dict):
        raise ConfigError(f"{context}.{field_name} must be a selector string or mapping.")
    selector = str(spec.get("selector") or "").strip()
    if not selector:
        raise ConfigError(f"{context}.{field_name}.selector is required.")
    transform = str(spec.get("transform") or "")
    if transform not in ALLOWED_TRANSFORMS:
        raise ConfigError(
            f"{context}.{field_name}.transform '{transform}' is not supported. "
            f"Allowed: {', '.join(sorted(t for t in ALLOWED_TRANSFORMS if t))}."
        )
    match = str(spec.get("match") or "first")
    if match not in ALLOWED_MATCH:
        raise ConfigError(f"{context}.{field_name}.match must be 'first' or 'last'.")
    attribute = spec.get("attribute")
    return FieldSelector(
        selector=selector,
        attribute=str(attribute) if attribute else None,
        transform=transform,
        match=match,
        default=str(spec.get("default") or ""),
    )


def _parse_pagination(raw: Any) -> PaginationConfig | None:
    if raw in (None, {}, False):
        return None
    if not isinstance(raw, dict):
        raise ConfigError("listing.pagination must be a mapping.")
    next_selector = str(raw.get("next") or raw.get("selector") or "").strip()
    if not next_selector:
        raise ConfigError("listing.pagination.next is required when pagination is set.")
    return PaginationConfig(
        next_selector=next_selector,
        attribute=str(raw.get("attribute") or "href"),
    )


def _require_mapping(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"'{key}' must be a mapping.")
    return value


def _require_str(data: dict[str, Any], key: str) -> str:
    value = str(data.get(key) or "").strip()
    if not value:
        raise ConfigError(f"'{key}' is required.")
    return value


def _positive_int(value: Any, default: int, name: str) -> int:
    if value is None:
        return default
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be an integer.") from exc
    if number < 1:
        raise ConfigError(f"{name} must be >= 1.")
    return number


def _non_negative_int(value: Any, default: int, name: str) -> int:
    if value is None:
        return default
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be an integer.") from exc
    if number < 0:
        raise ConfigError(f"{name} must be >= 0.")
    return number


def _positive_float(value: Any, default: float, name: str) -> float:
    if value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be a number.") from exc
    if number <= 0:
        raise ConfigError(f"{name} must be > 0.")
    return number


def _non_negative_float(value: Any, default: float, name: str) -> float:
    if value is None:
        return default
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name} must be a number.") from exc
    if number < 0:
        raise ConfigError(f"{name} must be >= 0.")
    return number
