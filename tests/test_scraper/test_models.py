"""Tests for scraper Pydantic validation models and DataQualityFlag enum.

Tests cover:
- ScrapedPrize validation (required/optional fields, category literal)
- ScrapedSponsor validation (required/optional fields, default list)
- ScrapedTimelineEvent validation (timezone-aware datetime enforcement)
- ScrapedJudgingCriteria validation (weight range 0-100)
- ScrapedHackathon construction (valid URL, complete/partial/minimal)
- ScrapedHackathon.compute_quality_flags() for complete/partial data
- DataQualityFlag IntFlag enum bitflag behavior
- Selectors module exports
"""

from datetime import UTC, datetime, timezone

import pytest
from pydantic import ValidationError

from hackeragent.db.models.enums import DataQualityFlag
from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)


class TestScrapedPrize:
    """ScrapedPrize Pydantic model validation."""

    def test_valid_prize_all_fields(self) -> None:
        prize = ScrapedPrize(
            name="Grand Prize",
            amount="$5,000",
            amount_numeric=5000.0,
            sponsor_name="TechCorp",
            category="grand",
        )
        assert prize.name == "Grand Prize"
        assert prize.amount == "$5,000"
        assert prize.amount_numeric == 5000.0
        assert prize.sponsor_name == "TechCorp"
        assert prize.category == "grand"

    def test_prize_with_only_required_fields(self) -> None:
        prize = ScrapedPrize(name="Basic Prize")
        assert prize.name == "Basic Prize"
        assert prize.amount is None
        assert prize.amount_numeric is None
        assert prize.sponsor_name is None
        assert prize.category is None

    def test_prize_category_valid_values(self) -> None:
        for cat in ("grand", "sponsor", "track"):
            prize = ScrapedPrize(name="Prize", category=cat)
            assert prize.category == cat

    def test_prize_category_none_allowed(self) -> None:
        prize = ScrapedPrize(name="Prize", category=None)
        assert prize.category is None

    def test_prize_missing_name_raises(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedPrize()  # type: ignore[call-arg]


class TestScrapedSponsor:
    """ScrapedSponsor Pydantic model validation."""

    def test_valid_sponsor_all_fields(self) -> None:
        sponsor = ScrapedSponsor(
            name="TechCorp",
            logo_url="https://example.com/logo.png",
            tier="gold",
            required_tech=["API v2", "SDK"],
        )
        assert sponsor.name == "TechCorp"
        assert sponsor.logo_url == "https://example.com/logo.png"
        assert sponsor.tier == "gold"
        assert sponsor.required_tech == ["API v2", "SDK"]

    def test_sponsor_defaults(self) -> None:
        sponsor = ScrapedSponsor(name="MinimalCorp")
        assert sponsor.name == "MinimalCorp"
        assert sponsor.logo_url is None
        assert sponsor.tier is None
        assert sponsor.required_tech == []

    def test_sponsor_missing_name_raises(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedSponsor()  # type: ignore[call-arg]


class TestScrapedTimelineEvent:
    """ScrapedTimelineEvent Pydantic model validation."""

    def test_valid_event_with_utc(self) -> None:
        event = ScrapedTimelineEvent(
            event_type="submission_end",
            event_date=datetime(2026, 2, 28, tzinfo=UTC),
            raw_text="Feb 28, 2026",
        )
        assert event.event_type == "submission_end"
        assert event.event_date.tzinfo is not None
        assert event.raw_text == "Feb 28, 2026"

    def test_event_with_non_utc_timezone(self) -> None:
        """Timezone-aware datetimes with non-UTC offset are accepted."""
        est = timezone(offset=__import__("datetime").timedelta(hours=-5))
        event = ScrapedTimelineEvent(
            event_type="registration_open",
            event_date=datetime(2026, 1, 15, 9, 0, tzinfo=est),
        )
        assert event.event_date.tzinfo is not None

    def test_event_rejects_naive_datetime(self) -> None:
        """Naive datetimes (no timezone) must be rejected."""
        with pytest.raises(ValidationError, match="timezone"):
            ScrapedTimelineEvent(
                event_type="submission_end",
                event_date=datetime(2026, 2, 28),  # No timezone
            )

    def test_event_optional_raw_text(self) -> None:
        event = ScrapedTimelineEvent(
            event_type="judging_start",
            event_date=datetime(2026, 3, 1, tzinfo=UTC),
        )
        assert event.raw_text is None


class TestScrapedJudgingCriteria:
    """ScrapedJudgingCriteria Pydantic model validation."""

    def test_valid_criteria(self) -> None:
        criteria = ScrapedJudgingCriteria(
            name="Innovation", weight=40.0, description="How innovative is the solution"
        )
        assert criteria.name == "Innovation"
        assert criteria.weight == 40.0
        assert criteria.description == "How innovative is the solution"

    def test_criteria_optional_fields(self) -> None:
        criteria = ScrapedJudgingCriteria(name="Creativity")
        assert criteria.weight is None
        assert criteria.description is None

    def test_criteria_weight_min_boundary(self) -> None:
        criteria = ScrapedJudgingCriteria(name="Test", weight=0.0)
        assert criteria.weight == 0.0

    def test_criteria_weight_max_boundary(self) -> None:
        criteria = ScrapedJudgingCriteria(name="Test", weight=100.0)
        assert criteria.weight == 100.0

    def test_criteria_negative_weight_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedJudgingCriteria(name="Test", weight=-1.0)

    def test_criteria_weight_over_100_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedJudgingCriteria(name="Test", weight=101.0)


class TestScrapedHackathon:
    """ScrapedHackathon Pydantic model validation."""

    def test_valid_hackathon_minimal(self) -> None:
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test Hackathon",
        )
        assert str(h.devpost_url) == "https://devpost.com/hackathons/test"
        assert h.title == "Test Hackathon"
        assert h.prizes == []
        assert h.sponsors == []
        assert h.timeline_events == []
        assert h.judging_criteria == []
        assert h.themes == []

    def test_valid_hackathon_complete(self, complete_hackathon) -> None:
        h = complete_hackathon
        assert h.title == "Complete Hackathon"
        assert len(h.prizes) == 2
        assert len(h.sponsors) == 1
        assert len(h.timeline_events) == 2
        assert len(h.judging_criteria) == 2

    def test_invalid_url_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedHackathon(
                devpost_url="not-a-valid-url",
                title="Bad URL Hack",
            )

    def test_missing_title_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedHackathon(
                devpost_url="https://devpost.com/hackathons/test",
            )  # type: ignore[call-arg]

    def test_missing_url_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ScrapedHackathon(title="No URL")  # type: ignore[call-arg]

    def test_optional_fields_default_none(self) -> None:
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
        )
        assert h.open_state is None
        assert h.thumbnail_url is None
        assert h.prize_amount_display is None
        assert h.registrations_count is None
        assert h.submission_count is None
        assert h.organization_name is None
        assert h.submission_period_dates is None
        assert h.description_html is None
        assert h.rules_html is None
        assert h.snapshot_path is None


class TestComputeQualityFlags:
    """ScrapedHackathon.compute_quality_flags() tests."""

    def test_complete_hackathon_returns_zero(self, complete_hackathon) -> None:
        flags = complete_hackathon.compute_quality_flags()
        assert flags == 0

    def test_minimal_hackathon_flags_all_missing(self, minimal_hackathon) -> None:
        flags = minimal_hackathon.compute_quality_flags()
        assert flags & DataQualityFlag.MISSING_PRIZES
        assert flags & DataQualityFlag.MISSING_SPONSORS
        assert flags & DataQualityFlag.MISSING_TIMELINE
        assert flags & DataQualityFlag.MISSING_JUDGING
        assert flags & DataQualityFlag.MISSING_DESCRIPTION
        assert flags & DataQualityFlag.MISSING_RULES

    def test_partial_hackathon_flags_specific_missing(self, partial_hackathon) -> None:
        flags = partial_hackathon.compute_quality_flags()
        # Has description and rules and timeline, but missing prizes/sponsors/judging
        assert flags & DataQualityFlag.MISSING_PRIZES
        assert flags & DataQualityFlag.MISSING_SPONSORS
        assert flags & DataQualityFlag.MISSING_JUDGING
        # Should NOT have these flags
        assert not (flags & DataQualityFlag.MISSING_DESCRIPTION)
        assert not (flags & DataQualityFlag.MISSING_RULES)
        assert not (flags & DataQualityFlag.MISSING_TIMELINE)

    def test_quality_flags_are_combinable(self) -> None:
        combined = DataQualityFlag.MISSING_PRIZES | DataQualityFlag.MISSING_SPONSORS
        assert combined & DataQualityFlag.MISSING_PRIZES
        assert combined & DataQualityFlag.MISSING_SPONSORS
        assert not (combined & DataQualityFlag.MISSING_TIMELINE)


class TestDataQualityFlag:
    """DataQualityFlag IntFlag enum tests."""

    def test_complete_is_zero(self) -> None:
        assert DataQualityFlag.COMPLETE == 0

    def test_flags_are_powers_of_two(self) -> None:
        flags = [
            DataQualityFlag.MISSING_PRIZES,
            DataQualityFlag.MISSING_SPONSORS,
            DataQualityFlag.MISSING_TIMELINE,
            DataQualityFlag.MISSING_JUDGING,
            DataQualityFlag.MISSING_RULES,
            DataQualityFlag.MISSING_DESCRIPTION,
            DataQualityFlag.PARSE_ERROR,
            DataQualityFlag.STALE_DATA,
        ]
        values = [f.value for f in flags]
        # Each should be a power of 2
        for v in values:
            assert v > 0
            assert (v & (v - 1)) == 0, f"{v} is not a power of 2"
        # All should be unique
        assert len(set(values)) == len(values)

    def test_flag_stores_as_integer(self) -> None:
        combined = (
            DataQualityFlag.MISSING_PRIZES | DataQualityFlag.MISSING_SPONSORS
        )
        int_val = int(combined)
        assert isinstance(int_val, int)
        # Can reconstruct from int
        restored = DataQualityFlag(int_val)
        assert restored & DataQualityFlag.MISSING_PRIZES
        assert restored & DataQualityFlag.MISSING_SPONSORS


class TestScrapedHackathonThemesCoercion:
    """ScrapedHackathon themes field coercion: dict-shaped themes to strings."""

    def test_themes_string_list_passthrough(self) -> None:
        """list[str] themes should pass through unchanged."""
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
            themes=["AI", "Health"],
        )
        assert h.themes == ["AI", "Health"]

    def test_themes_dict_list_coerced_to_strings(self) -> None:
        """list[dict] themes (from Devpost API) should be coerced to list[str]."""
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
            themes=[
                {"id": 6, "name": "ML/AI"},
                {"id": 2, "name": "Health"},
            ],
        )
        assert h.themes == ["ML/AI", "Health"]

    def test_themes_empty_list_unchanged(self) -> None:
        """Empty list should remain empty."""
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
            themes=[],
        )
        assert h.themes == []

    def test_themes_dict_missing_name_key_fallback(self) -> None:
        """Dict without 'name' key should fall back to str(item)."""
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
            themes=[{"id": 1}],
        )
        # Should not crash; should produce a string representation
        assert len(h.themes) == 1
        assert isinstance(h.themes[0], str)

    def test_themes_mixed_str_and_dict(self) -> None:
        """Mixed input of str and dict should be handled."""
        h = ScrapedHackathon(
            devpost_url="https://devpost.com/hackathons/test",
            title="Test",
            themes=["AI", {"id": 3, "name": "IoT"}],
        )
        assert h.themes == ["AI", "IoT"]


class TestSelectorsModule:
    """Selectors module centralizes CSS selectors."""

    def test_selectors_importable(self) -> None:
        from hackeragent.scraper.selectors import DevpostSelectors

        assert hasattr(DevpostSelectors, "JSON_LD_SCRIPT")
        assert hasattr(DevpostSelectors, "PRIZE_SECTION")
        assert hasattr(DevpostSelectors, "SPONSOR_LOGOS")
        assert hasattr(DevpostSelectors, "JUDGING_SECTION")
        assert hasattr(DevpostSelectors, "DESCRIPTION_SECTION")
        assert hasattr(DevpostSelectors, "RULES_SECTION")
        assert hasattr(DevpostSelectors, "PARTICIPANTS_COUNT")

    def test_selectors_are_strings(self) -> None:
        from hackeragent.scraper.selectors import DevpostSelectors

        selectors = DevpostSelectors()
        assert isinstance(selectors.JSON_LD_SCRIPT, str)
        assert isinstance(selectors.PRIZE_SECTION, str)
        assert len(selectors.JSON_LD_SCRIPT) > 0
