"""HTML parsing with configurable CSS selectors."""

from __future__ import annotations

import re
from urllib.parse import urljoin

from selectolax.lexbor import LexborHTMLParser, LexborNode

from catalog_scraper.config import FieldSelector, ScraperConfig
from catalog_scraper.models import CatalogItem

STAR_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
}
WHITESPACE_RE = re.compile(r"\s+")
PRICE_RE = re.compile(r"[-+]?\d+(?:[.,]\d+)?")


def parse_listing(
    html: str, page_url: str, config: ScraperConfig
) -> tuple[list[CatalogItem], str | None]:
    tree = LexborHTMLParser(html)
    items: list[CatalogItem] = []
    for node in tree.css(config.listing.item):
        fields = {
            name: extract_field(node, spec, page_url)
            for name, spec in config.listing.fields.items()
        }
        items.append(CatalogItem(fields=fields))

    next_url = None
    pagination = config.listing.pagination
    if pagination:
        next_node = tree.css_first(pagination.next_selector)
        if next_node is not None:
            href = _node_value(next_node, pagination.attribute)
            if href:
                next_url = urljoin(page_url, href)
    return items, next_url


def parse_product(html: str, page_url: str, config: ScraperConfig) -> dict[str, str]:
    tree = LexborHTMLParser(html)
    root = tree.body or tree.root
    if root is None:
        return {name: spec.default for name, spec in config.product.fields.items()}
    return {
        name: extract_field(root, spec, page_url) for name, spec in config.product.fields.items()
    }


def extract_field(node: LexborNode, spec: FieldSelector, page_url: str) -> str:
    matches = node.css(spec.selector)
    if not matches:
        return spec.default
    chosen = matches[-1] if spec.match == "last" else matches[0]
    raw = _node_value(chosen, spec.attribute)
    return apply_transform(raw, spec.transform, page_url) or spec.default


def apply_transform(value: str, transform: str, page_url: str) -> str:
    text = value.strip()
    if not transform or transform == "strip":
        return text
    if transform == "collapse_whitespace":
        return WHITESPACE_RE.sub(" ", text).strip()
    if transform == "star_rating":
        return _star_rating(text)
    if transform == "absolute_url":
        return urljoin(page_url, text) if text else ""
    if transform == "lowercase":
        return text.lower()
    if transform == "price_amount":
        match = PRICE_RE.search(text.replace(" ", ""))
        return match.group(0).replace(",", ".") if match else text
    return text


def _node_value(node: LexborNode, attribute: str | None) -> str:
    if attribute:
        return (node.attributes.get(attribute) or "").strip()
    return (node.text() or "").strip()


def _star_rating(class_value: str) -> str:
    tokens = class_value.replace(".", " ").split()
    for token in tokens:
        mapped = STAR_WORDS.get(token.lower())
        if mapped is not None:
            return mapped
        if token.isdigit() and token in {"0", "1", "2", "3", "4", "5"}:
            return token
    return class_value.strip()
