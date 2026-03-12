"""Tests for the prizes parser."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup


class TestParsePrizes:
    """Tests for parse_prizes function."""

    def test_extracts_all_prizes(self, sponsors_prizes_soup: BeautifulSoup):
        """Extracts all prize entries from the fixture."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        prizes = parse_prizes(sponsors_prizes_soup)
        assert len(prizes) == 5

    def test_prize_names_extracted(self, sponsors_prizes_soup: BeautifulSoup):
        """Prize names are correctly extracted."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        prizes = parse_prizes(sponsors_prizes_soup)
        names = [p.name for p in prizes]
        assert "Grand Prize" in names
        assert "Runner Up" in names
        assert "TechCorp Challenge Prize" in names
        assert "Best Design Award" in names
        assert "Community Choice" in names

    def test_monetary_amount_parsed(self, sponsors_prizes_soup: BeautifulSoup):
        """Dollar amounts are parsed to numeric values."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        prizes = parse_prizes(sponsors_prizes_soup)
        grand = next(p for p in prizes if p.name == "Grand Prize")
        assert grand.amount == "$5,000"
        assert grand.amount_numeric == 5000.0

    def test_non_monetary_prize_amount_is_none(self, sponsors_prizes_soup: BeautifulSoup):
        """Non-monetary prizes have amount_numeric as None."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        prizes = parse_prizes(sponsors_prizes_soup)
        design = next(p for p in prizes if p.name == "Best Design Award")
        assert design.amount == "Echo Dot (3rd Gen)"
        assert design.amount_numeric is None

    def test_returns_empty_list_on_missing_section(self, empty_soup: BeautifulSoup):
        """Returns empty list when no prize section exists."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        prizes = parse_prizes(empty_soup)
        assert prizes == []

    def test_returns_scraped_prize_models(self, sponsors_prizes_soup: BeautifulSoup):
        """Results are ScrapedPrize instances."""
        from hackeragent.scraper.parsers.prizes import parse_prizes
        from hackeragent.scraper.models import ScrapedPrize

        prizes = parse_prizes(sponsors_prizes_soup)
        assert all(isinstance(p, ScrapedPrize) for p in prizes)


class TestParsePrizesEdgeCases:
    """Edge case tests for prize parsing."""

    def test_malformed_amount_does_not_crash(self):
        """Malformed amount text doesn't crash the parser."""
        from hackeragent.scraper.parsers.prizes import parse_prizes

        html = """
        <div class="prize-list">
            <div class="prize">
                <h6 class="prize-title">Broken Prize</h6>
                <div class="prize-amount">???invalid???</div>
            </div>
        </div>
        """
        soup = BeautifulSoup(html, "lxml")
        prizes = parse_prizes(soup)
        assert len(prizes) == 1
        assert prizes[0].amount_numeric is None
