"""Timeline parser tests (standalone file for direct execution).

The verification command references this file directly:
  uv run pytest tests/test_scraper/test_timeline.py -x -q
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_soup(filename: str) -> BeautifulSoup:
    html = (FIXTURES_DIR / filename).read_text(encoding="utf-8")
    return BeautifulSoup(html, "lxml")


@pytest.fixture
def overview_soup() -> BeautifulSoup:
    return _load_soup("detail_overview.html")


class TestTimelineIntegration:
    """Integration tests for timeline parsing from fixture HTML."""

    def test_extracts_dates_from_json_ld(self, overview_soup: BeautifulSoup):
        """Extracts start/end dates from JSON-LD in overview fixture."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld
        from hackeragent.scraper.parsers.timeline import parse_timeline

        json_ld = extract_json_ld(overview_soup)
        events = parse_timeline(overview_soup, json_ld)

        assert len(events) >= 2
        types = {e.event_type for e in events}
        assert "submission_start" in types
        assert "submission_end" in types

    def test_all_dates_utc_aware(self, overview_soup: BeautifulSoup):
        """All extracted dates are timezone-aware (UTC)."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld
        from hackeragent.scraper.parsers.timeline import parse_timeline

        json_ld = extract_json_ld(overview_soup)
        events = parse_timeline(overview_soup, json_ld)

        for event in events:
            assert event.event_date.tzinfo is not None

    def test_json_ld_dates_converted_to_utc(self, overview_soup: BeautifulSoup):
        """JSON-LD dates with offsets are converted to UTC."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = extract_json_ld(overview_soup)
        events = extract_json_ld_dates(json_ld)

        # The fixture has startDate "2026-01-15T00:00:00-05:00"
        # which should be 2026-01-15T05:00:00+00:00 in UTC
        start = next(e for e in events if e.event_type == "submission_start")
        assert start.event_date.tzinfo == UTC
        assert start.event_date.hour == 5
