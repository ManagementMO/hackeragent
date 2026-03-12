"""Tests for the timeline parser."""

from __future__ import annotations

from datetime import UTC, datetime, timezone

import pytest
from bs4 import BeautifulSoup


class TestExtractJsonLdDates:
    """Tests for extract_json_ld_dates function."""

    def test_extracts_start_and_end_dates(self):
        """Extracts startDate and endDate from JSON-LD dict."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = {
            "@type": "Event",
            "startDate": "2026-01-15T00:00:00-05:00",
            "endDate": "2026-02-28T23:59:59-05:00",
        }

        events = extract_json_ld_dates(json_ld)
        assert len(events) == 2

        # All dates should be UTC-aware
        for event in events:
            assert event.event_date.tzinfo is not None

    def test_dates_converted_to_utc(self):
        """Dates from JSON-LD are converted to UTC."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = {
            "startDate": "2026-01-15T00:00:00-05:00",
        }

        events = extract_json_ld_dates(json_ld)
        assert len(events) == 1
        # -05:00 at midnight = 05:00 UTC
        assert events[0].event_date.hour == 5
        assert events[0].event_date.tzinfo == UTC

    def test_returns_empty_on_none(self):
        """Returns empty list when json_ld is None."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        assert extract_json_ld_dates(None) == []

    def test_returns_empty_on_missing_dates(self):
        """Returns empty list when JSON-LD has no date fields."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        assert extract_json_ld_dates({"@type": "Event"}) == []

    def test_event_types_assigned(self):
        """Events have correct event_type values."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = {
            "startDate": "2026-01-15T00:00:00Z",
            "endDate": "2026-02-28T23:59:59Z",
        }

        events = extract_json_ld_dates(json_ld)
        types = {e.event_type for e in events}
        assert "submission_start" in types
        assert "submission_end" in types


class TestParseTimeline:
    """Tests for parse_timeline function."""

    def test_extracts_timeline_from_overview(self, overview_soup: BeautifulSoup):
        """parse_timeline extracts dates from overview page with JSON-LD."""
        from hackeragent.scraper.parsers.timeline import parse_timeline
        from hackeragent.scraper.parsers.metadata import extract_json_ld

        json_ld = extract_json_ld(overview_soup)
        events = parse_timeline(overview_soup, json_ld)

        assert len(events) >= 2  # At least start and end from JSON-LD

    def test_all_dates_are_utc_aware(self, overview_soup: BeautifulSoup):
        """All parsed dates have UTC timezone."""
        from hackeragent.scraper.parsers.timeline import parse_timeline
        from hackeragent.scraper.parsers.metadata import extract_json_ld

        json_ld = extract_json_ld(overview_soup)
        events = parse_timeline(overview_soup, json_ld)

        for event in events:
            assert event.event_date.tzinfo is not None

    def test_returns_empty_on_missing_data(self, empty_soup: BeautifulSoup):
        """Returns empty list when no timeline data exists."""
        from hackeragent.scraper.parsers.timeline import parse_timeline

        events = parse_timeline(empty_soup, None)
        assert events == []

    def test_returns_scraped_timeline_event_models(self, overview_soup: BeautifulSoup):
        """Results are ScrapedTimelineEvent instances."""
        from hackeragent.scraper.parsers.timeline import parse_timeline
        from hackeragent.scraper.parsers.metadata import extract_json_ld
        from hackeragent.scraper.models import ScrapedTimelineEvent

        json_ld = extract_json_ld(overview_soup)
        events = parse_timeline(overview_soup, json_ld)
        assert all(isinstance(e, ScrapedTimelineEvent) for e in events)


class TestTimelineEdgeCases:
    """Edge case tests for timeline parsing."""

    def test_iso_format_without_offset(self):
        """Handles ISO dates without timezone offset (assumes UTC)."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = {"startDate": "2026-01-15T00:00:00Z"}
        events = extract_json_ld_dates(json_ld)
        assert len(events) == 1
        assert events[0].event_date.tzinfo is not None

    def test_malformed_date_does_not_crash(self):
        """Malformed dates don't crash the parser."""
        from hackeragent.scraper.parsers.timeline import extract_json_ld_dates

        json_ld = {"startDate": "not-a-date"}
        events = extract_json_ld_dates(json_ld)
        assert events == []
