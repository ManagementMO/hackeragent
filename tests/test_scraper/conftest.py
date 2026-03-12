"""Fixtures for scraper model tests."""

from datetime import UTC, datetime, timezone

import pytest

from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)


@pytest.fixture
def complete_hackathon() -> ScrapedHackathon:
    """A fully populated hackathon with all optional fields filled."""
    return ScrapedHackathon(
        devpost_url="https://devpost.com/hackathons/complete-hack",
        title="Complete Hackathon",
        open_state="open",
        thumbnail_url="https://example.com/thumb.png",
        prize_amount_display="$10,000",
        registrations_count=500,
        submission_count=120,
        themes=["AI", "Healthcare"],
        organization_name="TechCorp",
        submission_period_dates="Jan 15 - Feb 28, 2026",
        description_html="<p>A great hackathon</p>",
        rules_html="<p>Rules here</p>",
        prizes=[
            ScrapedPrize(
                name="Grand Prize",
                amount="$5,000",
                amount_numeric=5000.0,
                sponsor_name="TechCorp",
                category="grand",
            ),
            ScrapedPrize(name="Runner Up", amount="$2,000", amount_numeric=2000.0),
        ],
        sponsors=[
            ScrapedSponsor(
                name="TechCorp",
                logo_url="https://example.com/logo.png",
                tier="gold",
                required_tech=["API v2", "SDK"],
            ),
        ],
        timeline_events=[
            ScrapedTimelineEvent(
                event_type="submission_start",
                event_date=datetime(2026, 1, 15, tzinfo=UTC),
                raw_text="Jan 15, 2026",
            ),
            ScrapedTimelineEvent(
                event_type="submission_end",
                event_date=datetime(2026, 2, 28, tzinfo=UTC),
                raw_text="Feb 28, 2026",
            ),
        ],
        judging_criteria=[
            ScrapedJudgingCriteria(
                name="Innovation", weight=40.0, description="How innovative"
            ),
            ScrapedJudgingCriteria(
                name="Execution", weight=30.0, description="How well executed"
            ),
        ],
        snapshot_path="data/snapshots/complete-hack/2026-01-15/overview.html",
    )


@pytest.fixture
def partial_hackathon() -> ScrapedHackathon:
    """A hackathon with missing sections (no prizes, no sponsors, no judging)."""
    return ScrapedHackathon(
        devpost_url="https://devpost.com/hackathons/partial-hack",
        title="Partial Hackathon",
        description_html="<p>Some description</p>",
        rules_html="<p>Some rules</p>",
        timeline_events=[
            ScrapedTimelineEvent(
                event_type="submission_end",
                event_date=datetime(2026, 3, 1, tzinfo=UTC),
            ),
        ],
    )


@pytest.fixture
def minimal_hackathon() -> ScrapedHackathon:
    """A hackathon with only required fields (url + title)."""
    return ScrapedHackathon(
        devpost_url="https://devpost.com/hackathons/minimal-hack",
        title="Minimal Hackathon",
    )
