"""Tests for scrape run statistical validation."""

import pytest

from hackeragent.scraper.validator import validate_scrape_run


class TestValidateScrapeRun:
    """Tests for statistical anomaly detection on scrape runs."""

    def test_no_previous_runs_returns_no_warnings(self):
        """With no history to compare, validation should return no warnings."""
        stats = {"total_listed": 100, "total_scraped": 90, "total_errors": 5, "total_validation_flags": 10}
        warnings = validate_scrape_run(stats, previous_runs=[])
        assert warnings == []

    def test_normal_run_returns_no_warnings(self):
        """A run within normal ranges should produce no warnings."""
        prev = [
            _make_run(total_listed=100, total_scraped=90, total_errors=5, total_validation_flags=10),
            _make_run(total_listed=110, total_scraped=100, total_errors=3, total_validation_flags=8),
            _make_run(total_listed=95, total_scraped=85, total_errors=4, total_validation_flags=9),
        ]
        stats = {
            "total_listed": 105,
            "total_scraped": 95,
            "total_errors": 4,
            "total_validation_flags": 9,
        }
        warnings = validate_scrape_run(stats, prev)
        assert warnings == []

    def test_low_total_listed_triggers_warning(self):
        """total_listed < 50% of average should trigger a warning."""
        prev = [
            _make_run(total_listed=100),
            _make_run(total_listed=110),
            _make_run(total_listed=105),
        ]
        stats = {
            "total_listed": 40,  # Less than 50% of ~105 average
            "total_scraped": 35,
            "total_errors": 2,
            "total_validation_flags": 5,
        }
        warnings = validate_scrape_run(stats, prev)
        assert len(warnings) >= 1
        assert any("total_listed" in w.lower() or "listed" in w.lower() for w in warnings)

    def test_high_validation_flags_triggers_warning(self):
        """total_validation_flags > 50% of total_scraped should trigger warning."""
        prev = [_make_run(total_listed=100)]
        stats = {
            "total_listed": 100,
            "total_scraped": 80,
            "total_errors": 5,
            "total_validation_flags": 50,  # 50/80 = 62.5% > 50%
        }
        warnings = validate_scrape_run(stats, prev)
        assert len(warnings) >= 1
        assert any("validation" in w.lower() or "quality" in w.lower() for w in warnings)

    def test_high_errors_triggers_warning(self):
        """total_errors > 20% of total_scraped should trigger warning."""
        prev = [_make_run(total_listed=100)]
        stats = {
            "total_listed": 100,
            "total_scraped": 80,
            "total_errors": 20,  # 20/80 = 25% > 20%
            "total_validation_flags": 5,
        }
        warnings = validate_scrape_run(stats, prev)
        assert len(warnings) >= 1
        assert any("error" in w.lower() for w in warnings)

    def test_multiple_warnings_accumulated(self):
        """Multiple anomalies should produce multiple warnings."""
        prev = [_make_run(total_listed=100)]
        stats = {
            "total_listed": 30,  # Low
            "total_scraped": 20,
            "total_errors": 10,  # 50% error rate
            "total_validation_flags": 15,  # 75% quality issues
        }
        warnings = validate_scrape_run(stats, prev)
        assert len(warnings) >= 2


def _make_run(
    total_listed: int = 100,
    total_scraped: int = 90,
    total_errors: int = 5,
    total_validation_flags: int = 10,
) -> object:
    """Create a mock ScrapeRun-like object with stats."""

    class MockRun:
        pass

    run = MockRun()
    run.total_listed = total_listed
    run.total_scraped = total_scraped
    run.total_errors = total_errors
    run.total_validation_flags = total_validation_flags
    return run
