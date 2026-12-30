"""Shared data structures for scraped catalog records."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class CatalogItem:
    """A single catalog record stored as an ordered field mapping."""

    fields: dict[str, str] = field(default_factory=dict)

    def get(self, key: str, default: str = "") -> str:
        return self.fields.get(key, default)

    def merge(self, extra: dict[str, str]) -> CatalogItem:
        merged = dict(self.fields)
        for key, value in extra.items():
            if value:
                merged[key] = value
        return CatalogItem(fields=merged)

    def as_row(self, columns: list[str]) -> list[str]:
        return [self.fields.get(column, "") for column in columns]
