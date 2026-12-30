"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def books_config_path() -> Path:
    return Path("configs/books_toscrape.yaml")


@pytest.fixture
def mini_config_path() -> Path:
    return FIXTURES / "mini_catalog" / "config.yaml"
