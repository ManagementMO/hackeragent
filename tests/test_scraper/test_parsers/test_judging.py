"""Tests for the judging criteria parser."""

from __future__ import annotations

import pytest
from bs4 import BeautifulSoup


class TestParseJudgingCriteria:
    """Tests for parse_judging_criteria function."""

    def test_extracts_all_criteria(self, overview_soup: BeautifulSoup):
        """Extracts all judging criteria from the fixture."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        criteria = parse_judging_criteria(overview_soup)
        assert len(criteria) == 4

    def test_criteria_names_extracted(self, overview_soup: BeautifulSoup):
        """Criteria names are correctly extracted."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        criteria = parse_judging_criteria(overview_soup)
        names = [c.name for c in criteria]
        assert "Innovation" in names
        assert "Technical Complexity" in names
        assert "Impact" in names
        assert "Presentation" in names

    def test_criteria_weights_extracted(self, overview_soup: BeautifulSoup):
        """Criteria weights are correctly parsed as percentages."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        criteria = parse_judging_criteria(overview_soup)
        innovation = next(c for c in criteria if c.name == "Innovation")
        assert innovation.weight == 40.0

        tech = next(c for c in criteria if c.name == "Technical Complexity")
        assert tech.weight == 30.0

    def test_criteria_descriptions_extracted(self, overview_soup: BeautifulSoup):
        """Criteria descriptions are extracted."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        criteria = parse_judging_criteria(overview_soup)
        innovation = next(c for c in criteria if c.name == "Innovation")
        assert innovation.description is not None
        assert "novel" in innovation.description.lower() or "creative" in innovation.description.lower()

    def test_returns_empty_list_on_missing_section(self, empty_soup: BeautifulSoup):
        """Returns empty list when no judging section exists."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        criteria = parse_judging_criteria(empty_soup)
        assert criteria == []

    def test_returns_scraped_judging_criteria_models(self, overview_soup: BeautifulSoup):
        """Results are ScrapedJudgingCriteria instances."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria
        from hackeragent.scraper.models import ScrapedJudgingCriteria

        criteria = parse_judging_criteria(overview_soup)
        assert all(isinstance(c, ScrapedJudgingCriteria) for c in criteria)


class TestJudgingEdgeCases:
    """Edge case tests for judging criteria parsing."""

    def test_unstructured_prose_creates_single_entry(self):
        """Unstructured judging text creates a single entry."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        html = """
        <div class="judging-criteria">
            <p>Projects will be judged on creativity, technical merit, and potential impact.
            The judges will consider overall quality and presentation.</p>
        </div>
        """
        soup = BeautifulSoup(html, "lxml")
        criteria = parse_judging_criteria(soup)
        assert len(criteria) == 1
        assert criteria[0].name == "unstructured"
        assert criteria[0].weight is None
        assert "creativity" in criteria[0].description.lower()

    def test_weight_without_percent_sign(self):
        """Handles weight values without percent sign."""
        from hackeragent.scraper.parsers.judging import parse_judging_criteria

        html = """
        <div class="judging-criteria">
            <div class="criterion">
                <h6 class="criterion-name">Test</h6>
                <span class="criterion-weight">50</span>
            </div>
        </div>
        """
        soup = BeautifulSoup(html, "lxml")
        criteria = parse_judging_criteria(soup)
        assert len(criteria) == 1
        assert criteria[0].weight == 50.0
