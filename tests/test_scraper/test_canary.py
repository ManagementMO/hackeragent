"""Tests for canary hackathon verification."""

import pytest

from hackeragent.scraper.canary import CANARY_HACKATHONS, verify_canaries
from hackeragent.scraper.models import ScrapedHackathon, ScrapedPrize


class TestVerifyCanaries:
    """Tests for canary verification system."""

    def test_canary_pass_when_all_expected_data_present(self):
        """All canary hackathons present with correct data should pass."""
        scraped = {}
        for canary in CANARY_HACKATHONS:
            url = canary["devpost_url"]
            prizes = []
            if canary.get("expected_has_prizes"):
                min_prizes = canary.get("expected_min_prizes", 1)
                prizes = [
                    ScrapedPrize(name=f"Prize {i}")
                    for i in range(min_prizes)
                ]
            scraped[url] = ScrapedHackathon(
                devpost_url=url,
                title=canary["expected_title"],
                prizes=prizes,
            )

        passed, messages = verify_canaries(scraped)
        assert passed is True
        assert len(messages) == 0

    def test_canary_fail_when_hackathon_missing(self):
        """Missing canary hackathon should cause failure."""
        passed, messages = verify_canaries({})
        assert passed is False
        assert len(messages) >= 1
        assert any("not found" in m.lower() or "missing" in m.lower() for m in messages)

    def test_canary_fail_on_title_mismatch(self):
        """Wrong title for canary hackathon should cause failure."""
        scraped = {}
        for canary in CANARY_HACKATHONS:
            url = canary["devpost_url"]
            scraped[url] = ScrapedHackathon(
                devpost_url=url,
                title="WRONG TITLE",
            )

        passed, messages = verify_canaries(scraped)
        assert passed is False
        assert any("title" in m.lower() for m in messages)

    def test_canary_with_custom_definitions(self):
        """Custom canary definitions should be used when provided."""
        custom_canaries = [
            {
                "devpost_url": "https://custom-hack.devpost.com",
                "expected_title": "Custom Hackathon",
                "expected_has_prizes": False,
            }
        ]
        scraped = {
            "https://custom-hack.devpost.com": ScrapedHackathon(
                devpost_url="https://custom-hack.devpost.com",
                title="Custom Hackathon",
            )
        }

        passed, messages = verify_canaries(scraped, canary_defs=custom_canaries)
        assert passed is True
        assert len(messages) == 0

    def test_canary_fail_when_prizes_expected_but_missing(self):
        """Canary expecting prizes should fail if no prizes scraped."""
        canaries_with_prizes = [
            c for c in CANARY_HACKATHONS if c.get("expected_has_prizes")
        ]
        if not canaries_with_prizes:
            pytest.skip("No canary hackathons expect prizes")

        canary = canaries_with_prizes[0]
        scraped = {
            canary["devpost_url"]: ScrapedHackathon(
                devpost_url=canary["devpost_url"],
                title=canary["expected_title"],
                prizes=[],  # Expected prizes but none found
            )
        }

        passed, messages = verify_canaries(
            scraped, canary_defs=[canary]
        )
        assert passed is False
        assert any("prize" in m.lower() for m in messages)

    def test_at_least_three_canary_hackathons_defined(self):
        """CANARY_HACKATHONS should have at least 3 entries."""
        assert len(CANARY_HACKATHONS) >= 3

    def test_canary_hackathons_have_required_fields(self):
        """Each canary should have devpost_url and expected_title."""
        for canary in CANARY_HACKATHONS:
            assert "devpost_url" in canary
            assert "expected_title" in canary
