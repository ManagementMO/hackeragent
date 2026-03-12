"""Tests for deadline evaluation functions."""

from datetime import UTC, datetime, timedelta

import pytest

from hackeragent.db.models import Hackathon, TimelineEvent
from hackeragent.scraper.deadline import get_submission_deadline, has_sufficient_lead_time


@pytest.fixture
async def hackathon_with_future_deadline(db_session):
    """Create a hackathon with a submission_end 72 hours from now."""
    hackathon = Hackathon(
        devpost_url="https://future-hack.devpost.com",
        name="Future Hackathon",
    )
    db_session.add(hackathon)
    await db_session.flush()

    deadline = datetime.now(UTC) + timedelta(hours=72)
    event = TimelineEvent(
        hackathon_id=hackathon.id,
        event_type="submission_end",
        event_date=deadline,
        raw_text="72 hours from now",
    )
    db_session.add(event)
    await db_session.flush()

    return hackathon, deadline


@pytest.fixture
async def hackathon_with_near_deadline(db_session):
    """Create a hackathon with a submission_end 24 hours from now."""
    hackathon = Hackathon(
        devpost_url="https://near-hack.devpost.com",
        name="Near Hackathon",
    )
    db_session.add(hackathon)
    await db_session.flush()

    deadline = datetime.now(UTC) + timedelta(hours=24)
    event = TimelineEvent(
        hackathon_id=hackathon.id,
        event_type="submission_end",
        event_date=deadline,
        raw_text="24 hours from now",
    )
    db_session.add(event)
    await db_session.flush()

    return hackathon, deadline


@pytest.fixture
async def hackathon_with_past_deadline(db_session):
    """Create a hackathon with a submission_end in the past."""
    hackathon = Hackathon(
        devpost_url="https://past-hack.devpost.com",
        name="Past Hackathon",
    )
    db_session.add(hackathon)
    await db_session.flush()

    deadline = datetime.now(UTC) - timedelta(hours=12)
    event = TimelineEvent(
        hackathon_id=hackathon.id,
        event_type="submission_end",
        event_date=deadline,
        raw_text="12 hours ago",
    )
    db_session.add(event)
    await db_session.flush()

    return hackathon, deadline


@pytest.fixture
async def hackathon_without_deadline(db_session):
    """Create a hackathon with no submission_end TimelineEvent."""
    hackathon = Hackathon(
        devpost_url="https://no-deadline-hack.devpost.com",
        name="No Deadline Hackathon",
    )
    db_session.add(hackathon)
    await db_session.flush()

    return hackathon


class TestHasSufficientLeadTime:
    """Tests for has_sufficient_lead_time function."""

    @pytest.mark.asyncio
    async def test_returns_true_with_sufficient_time(
        self, db_session, hackathon_with_future_deadline
    ):
        """72h remaining with min_hours=48 should return True."""
        hackathon, _ = hackathon_with_future_deadline
        result = await has_sufficient_lead_time(
            db_session, hackathon.id, min_hours=48
        )
        assert result is True

    @pytest.mark.asyncio
    async def test_returns_false_with_insufficient_time(
        self, db_session, hackathon_with_near_deadline
    ):
        """24h remaining with min_hours=48 should return False."""
        hackathon, _ = hackathon_with_near_deadline
        result = await has_sufficient_lead_time(
            db_session, hackathon.id, min_hours=48
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_for_past_deadline(
        self, db_session, hackathon_with_past_deadline
    ):
        """Past deadline should return False."""
        hackathon, _ = hackathon_with_past_deadline
        result = await has_sufficient_lead_time(
            db_session, hackathon.id, min_hours=48
        )
        assert result is False

    @pytest.mark.asyncio
    async def test_returns_false_when_no_submission_end(
        self, db_session, hackathon_without_deadline
    ):
        """No submission_end event should return False."""
        hackathon = hackathon_without_deadline
        result = await has_sufficient_lead_time(
            db_session, hackathon.id, min_hours=48
        )
        assert result is False


class TestGetSubmissionDeadline:
    """Tests for get_submission_deadline function."""

    @pytest.mark.asyncio
    async def test_returns_event_date(
        self, db_session, hackathon_with_future_deadline
    ):
        """Should return the event_date of the submission_end event."""
        hackathon, expected_deadline = hackathon_with_future_deadline
        result = await get_submission_deadline(db_session, hackathon.id)
        assert result is not None
        # Compare within 1 second tolerance (datetime precision)
        assert abs((result - expected_deadline).total_seconds()) < 1

    @pytest.mark.asyncio
    async def test_returns_none_when_no_event(
        self, db_session, hackathon_without_deadline
    ):
        """Should return None when no submission_end event exists."""
        hackathon = hackathon_without_deadline
        result = await get_submission_deadline(db_session, hackathon.id)
        assert result is None
