"""Export scraped catalog items to Excel, CSV, and SQLite."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from catalog_scraper.models import CatalogItem

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)
MAX_COLUMN_WIDTH = 60
MIN_COLUMN_WIDTH = 10


class ExportError(ValueError):
    """Raised when the output path or format is not supported."""


def infer_format(path: Path) -> str:
    suffix = path.suffix.lower()
    mapping = {
        ".xlsx": "xlsx",
        ".csv": "csv",
        ".sqlite": "sqlite",
        ".db": "sqlite",
    }
    if suffix not in mapping:
        raise ExportError(
            f"Cannot infer export format from '{path.name}'. Use .xlsx, .csv, .sqlite, or .db."
        )
    return mapping[suffix]


def export_items(
    items: list[CatalogItem],
    path: str | Path,
    columns: list[str],
    fmt: str | None = None,
) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    export_format = fmt or infer_format(output)
    if export_format == "xlsx":
        write_xlsx(items, output, columns)
    elif export_format == "csv":
        write_csv(items, output, columns)
    elif export_format == "sqlite":
        write_sqlite(items, output, columns)
    else:
        raise ExportError(f"Unsupported export format: {export_format}")
    return output


def write_csv(items: list[CatalogItem], path: Path, columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for item in items:
            writer.writerow(item.as_row(columns))


def write_xlsx(items: list[CatalogItem], path: Path, columns: list[str]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "products"
    sheet.append(columns)
    for item in items:
        sheet.append(item.as_row(columns))
    _style_header(sheet, len(columns))
    _autofit_columns(sheet, columns, items)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    workbook.save(path)


def write_sqlite(items: list[CatalogItem], path: Path, columns: list[str]) -> None:
    safe_columns = [_sqlite_identifier(column) for column in columns]
    column_defs = ", ".join(f'"{name}" TEXT' for name in safe_columns)
    placeholders = ", ".join("?" for _ in safe_columns)
    quoted = ", ".join(f'"{name}"' for name in safe_columns)
    unique_key = "url" if "url" in safe_columns else safe_columns[0]

    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE IF EXISTS products")
        connection.execute(f'CREATE TABLE products ({column_defs}, UNIQUE("{unique_key}"))')
        connection.executemany(
            f"INSERT OR REPLACE INTO products ({quoted}) VALUES ({placeholders})",
            [item.as_row(columns) for item in items],
        )
        connection.commit()


def _style_header(sheet: Worksheet, column_count: int) -> None:
    sheet.row_dimensions[1].height = 22
    for index in range(1, column_count + 1):
        cell = sheet.cell(row=1, column=index)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER


def _autofit_columns(sheet: Worksheet, columns: list[str], items: list[CatalogItem]) -> None:
    for index, column in enumerate(columns, start=1):
        values = [column, *[item.get(column) for item in items]]
        width = min(
            MAX_COLUMN_WIDTH, max(MIN_COLUMN_WIDTH, max(len(value) for value in values) + 2)
        )
        sheet.column_dimensions[get_column_letter(index)].width = width
        for row in range(2, len(items) + 2):
            cell = sheet.cell(row=row, column=index)
            cell.alignment = Alignment(vertical="center", wrap_text=False)
            cell.border = THIN_BORDER


def _sqlite_identifier(name: str) -> str:
    cleaned = "".join(char if char.isalnum() or char == "_" else "_" for char in name).strip("_")
    if not cleaned:
        raise ExportError(f"Invalid column name: {name!r}")
    if cleaned[0].isdigit():
        cleaned = f"c_{cleaned}"
    return cleaned
