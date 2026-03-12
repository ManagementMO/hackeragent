"""Shared fixtures for parser tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from bs4 import BeautifulSoup

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


def _load_soup(filename: str) -> BeautifulSoup:
    """Load an HTML fixture and return a BeautifulSoup object."""
    html = (FIXTURES_DIR / filename).read_text(encoding="utf-8")
    return BeautifulSoup(html, "lxml")


@pytest.fixture
def overview_soup() -> BeautifulSoup:
    """BeautifulSoup parsed from the overview fixture."""
    return _load_soup("detail_overview.html")


@pytest.fixture
def sponsors_prizes_soup() -> BeautifulSoup:
    """BeautifulSoup parsed from the sponsors/prizes fixture."""
    return _load_soup("detail_sponsors_prizes.html")


@pytest.fixture
def rules_soup() -> BeautifulSoup:
    """BeautifulSoup parsed from the rules fixture."""
    return _load_soup("detail_rules.html")


@pytest.fixture
def empty_soup() -> BeautifulSoup:
    """A minimal empty HTML page for edge case testing."""
    return BeautifulSoup("<html><body></body></html>", "lxml")
