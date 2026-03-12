"""Tests for the sponsors parser."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup


class TestParseSponsors:
    """Tests for parse_sponsors function."""

    def test_extracts_all_sponsors(self, sponsors_prizes_soup: BeautifulSoup):
        """Extracts all sponsor entries from the fixture."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors

        sponsors = parse_sponsors(sponsors_prizes_soup)
        assert len(sponsors) == 3

    def test_sponsor_names_extracted(self, sponsors_prizes_soup: BeautifulSoup):
        """Sponsor names are correctly extracted."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors

        sponsors = parse_sponsors(sponsors_prizes_soup)
        names = [s.name for s in sponsors]
        assert "TechCorp" in names
        assert "CloudServ" in names
        assert "DataFlow Inc" in names

    def test_sponsor_logo_urls_extracted(self, sponsors_prizes_soup: BeautifulSoup):
        """Sponsor logo URLs are extracted from img tags."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors

        sponsors = parse_sponsors(sponsors_prizes_soup)
        techcorp = next(s for s in sponsors if s.name == "TechCorp")
        assert techcorp.logo_url is not None
        assert "challengepost/sponsors/logos" in techcorp.logo_url

    def test_sponsor_tiers_extracted(self, sponsors_prizes_soup: BeautifulSoup):
        """Sponsor tier information is extracted from section headers."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors

        sponsors = parse_sponsors(sponsors_prizes_soup)
        techcorp = next(s for s in sponsors if s.name == "TechCorp")
        dataflow = next(s for s in sponsors if s.name == "DataFlow Inc")
        assert techcorp.tier == "Gold"
        assert dataflow.tier == "Silver"

    def test_returns_empty_list_on_missing_section(self, empty_soup: BeautifulSoup):
        """Returns empty list when no sponsor section exists."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors

        sponsors = parse_sponsors(empty_soup)
        assert sponsors == []

    def test_returns_scraped_sponsor_models(self, sponsors_prizes_soup: BeautifulSoup):
        """Results are ScrapedSponsor instances."""
        from hackeragent.scraper.parsers.sponsors import parse_sponsors
        from hackeragent.scraper.models import ScrapedSponsor

        sponsors = parse_sponsors(sponsors_prizes_soup)
        assert all(isinstance(s, ScrapedSponsor) for s in sponsors)
