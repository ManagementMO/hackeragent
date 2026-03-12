"""Tests for the metadata parser."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup


class TestExtractJsonLd:
    """Tests for extract_json_ld function."""

    def test_extracts_json_ld_from_overview(self, overview_soup: BeautifulSoup):
        """Extracts JSON-LD from the overview fixture."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld

        json_ld = extract_json_ld(overview_soup)
        assert json_ld is not None
        assert json_ld["@type"] == "Event"
        assert json_ld["name"] == "AI Innovation Challenge 2026"

    def test_returns_none_on_missing_json_ld(self, empty_soup: BeautifulSoup):
        """Returns None when no JSON-LD script tag exists."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld

        assert extract_json_ld(empty_soup) is None

    def test_returns_none_on_invalid_json(self):
        """Returns None when JSON-LD contains invalid JSON."""
        from hackeragent.scraper.parsers.metadata import extract_json_ld

        html = '<html><head><script type="application/ld+json">{invalid json</script></head></html>'
        soup = BeautifulSoup(html, "lxml")
        assert extract_json_ld(soup) is None


class TestParseMetadata:
    """Tests for parse_metadata function."""

    def test_extracts_description_html(self, overview_soup: BeautifulSoup):
        """Extracts description HTML from overview page."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup)
        assert metadata["description_html"] is not None
        assert "healthcare" in metadata["description_html"].lower()

    def test_extracts_rules_html(self, overview_soup: BeautifulSoup, rules_soup: BeautifulSoup):
        """Extracts rules HTML from rules page."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup, rules_soup)
        assert metadata["rules_html"] is not None
        assert "eligibility" in metadata["rules_html"].lower()

    def test_extracts_themes(self, overview_soup: BeautifulSoup):
        """Extracts theme tags from overview page."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup)
        assert "themes" in metadata
        assert "Artificial Intelligence" in metadata["themes"]
        assert "Healthcare" in metadata["themes"]

    def test_returns_none_for_missing_sections(self, empty_soup: BeautifulSoup):
        """Returns None for missing sections instead of crashing."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(empty_soup)
        assert metadata["description_html"] is None
        assert metadata["rules_html"] is None
        assert metadata["themes"] == []

    def test_rules_html_none_without_rules_soup(self, overview_soup: BeautifulSoup):
        """Rules HTML is None when no rules soup provided."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup, rules_soup=None)
        assert metadata["rules_html"] is None

    def test_extracts_participant_count(self, overview_soup: BeautifulSoup):
        """Extracts participant count from navigation label."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup)
        assert metadata.get("registrations_count") == 523

    def test_extracts_submission_count(self, overview_soup: BeautifulSoup):
        """Extracts submission count from navigation label."""
        from hackeragent.scraper.parsers.metadata import parse_metadata

        metadata = parse_metadata(overview_soup)
        assert metadata.get("submission_count") == 87
