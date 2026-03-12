"""Tests for Phase 2 database ORM models.

Tests cover:
- Prize model creation and cascade delete with Hackathon
- Sponsor model unique constraint on name
- HackathonSponsor join table with unique constraint on (hackathon_id, sponsor_id)
- TimelineEvent with timezone-aware dates
- JudgingCriteria with nullable weight
- ScrapeRun model with default values
- Hackathon extended columns (data_quality, changelog, etc.)
- DataQualityFlag bitflag storage and retrieval on Hackathon.data_quality
"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from hackeragent.db.models.enums import DataQualityFlag, PipelineState
from hackeragent.db.models.hackathon import Hackathon
from hackeragent.db.models.judging_criteria import JudgingCriteria
from hackeragent.db.models.prize import Prize
from hackeragent.db.models.scrape_run import ScrapeRun
from hackeragent.db.models.sponsor import HackathonSponsor, Sponsor
from hackeragent.db.models.timeline_event import TimelineEvent


class TestPrizeModel:
    """Prize ORM model tests."""

    async def test_create_prize_with_hackathon(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/prize-test",
            name="Prize Test Hack",
        )
        db_session.add(hackathon)
        await db_session.flush()

        prize = Prize(
            hackathon_id=hackathon.id,
            name="Grand Prize",
            amount_text="$5,000",
            amount_numeric=5000.0,
            sponsor_name="TechCorp",
            category="grand",
            description="The top prize",
        )
        db_session.add(prize)
        await db_session.flush()

        result = await db_session.execute(
            select(Prize).where(Prize.hackathon_id == hackathon.id)
        )
        fetched = result.scalar_one()
        assert fetched.name == "Grand Prize"
        assert fetched.amount_text == "$5,000"
        assert fetched.amount_numeric == 5000.0
        assert fetched.sponsor_name == "TechCorp"
        assert fetched.category == "grand"

    async def test_prize_cascade_delete(self, db_session) -> None:
        """Deleting a hackathon should cascade delete its prizes."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/cascade-prize",
            name="Cascade Prize Test",
        )
        db_session.add(hackathon)
        await db_session.flush()

        prize = Prize(
            hackathon_id=hackathon.id,
            name="Delete Me Prize",
        )
        db_session.add(prize)
        await db_session.flush()

        prize_id = prize.id
        await db_session.delete(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(Prize).where(Prize.id == prize_id)
        )
        assert result.scalar_one_or_none() is None


class TestSponsorModel:
    """Sponsor and HackathonSponsor ORM model tests."""

    async def test_create_sponsor(self, db_session) -> None:
        sponsor = Sponsor(
            name="UniqueSponsor",
            logo_url="https://example.com/logo.png",
        )
        db_session.add(sponsor)
        await db_session.flush()

        result = await db_session.execute(
            select(Sponsor).where(Sponsor.name == "UniqueSponsor")
        )
        fetched = result.scalar_one()
        assert fetched.name == "UniqueSponsor"
        assert fetched.logo_url == "https://example.com/logo.png"

    async def test_sponsor_name_unique_constraint(self, db_session) -> None:
        """Duplicate sponsor names should raise IntegrityError."""
        s1 = Sponsor(name="DuplicateSponsor")
        db_session.add(s1)
        await db_session.flush()

        s2 = Sponsor(name="DuplicateSponsor")
        db_session.add(s2)
        with pytest.raises(IntegrityError):
            await db_session.flush()

    async def test_hackathon_sponsor_link(self, db_session) -> None:
        """Link a sponsor to a hackathon via HackathonSponsor join table."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/sponsor-link",
            name="Sponsor Link Test",
        )
        sponsor = Sponsor(name="LinkedSponsor")
        db_session.add_all([hackathon, sponsor])
        await db_session.flush()

        link = HackathonSponsor(
            hackathon_id=hackathon.id,
            sponsor_id=sponsor.id,
            tier="gold",
            required_tech=["API v2", "SDK"],
        )
        db_session.add(link)
        await db_session.flush()

        result = await db_session.execute(
            select(HackathonSponsor).where(
                HackathonSponsor.hackathon_id == hackathon.id
            )
        )
        fetched = result.scalar_one()
        assert fetched.tier == "gold"
        assert fetched.required_tech == ["API v2", "SDK"]

    async def test_hackathon_sponsor_unique_constraint(self, db_session) -> None:
        """Duplicate (hackathon_id, sponsor_id) should raise IntegrityError."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/sponsor-unique",
            name="Sponsor Unique Test",
        )
        sponsor = Sponsor(name="UniqueLinkSponsor")
        db_session.add_all([hackathon, sponsor])
        await db_session.flush()

        link1 = HackathonSponsor(
            hackathon_id=hackathon.id, sponsor_id=sponsor.id, tier="gold"
        )
        db_session.add(link1)
        await db_session.flush()

        link2 = HackathonSponsor(
            hackathon_id=hackathon.id, sponsor_id=sponsor.id, tier="silver"
        )
        db_session.add(link2)
        with pytest.raises(IntegrityError):
            await db_session.flush()


class TestTimelineEventModel:
    """TimelineEvent ORM model tests."""

    async def test_create_timeline_event_tz_aware(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/timeline-test",
            name="Timeline Test",
        )
        db_session.add(hackathon)
        await db_session.flush()

        event = TimelineEvent(
            hackathon_id=hackathon.id,
            event_type="submission_end",
            event_date=datetime(2026, 2, 28, 23, 59, 59, tzinfo=UTC),
            raw_text="Feb 28, 2026 11:59 PM UTC",
        )
        db_session.add(event)
        await db_session.flush()

        result = await db_session.execute(
            select(TimelineEvent).where(TimelineEvent.hackathon_id == hackathon.id)
        )
        fetched = result.scalar_one()
        assert fetched.event_type == "submission_end"
        assert fetched.event_date.tzinfo is not None
        assert fetched.raw_text == "Feb 28, 2026 11:59 PM UTC"

    async def test_timeline_event_cascade_delete(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/timeline-cascade",
            name="Timeline Cascade",
        )
        db_session.add(hackathon)
        await db_session.flush()

        event = TimelineEvent(
            hackathon_id=hackathon.id,
            event_type="registration_open",
            event_date=datetime(2026, 1, 1, tzinfo=UTC),
        )
        db_session.add(event)
        await db_session.flush()
        event_id = event.id

        await db_session.delete(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(TimelineEvent).where(TimelineEvent.id == event_id)
        )
        assert result.scalar_one_or_none() is None


class TestJudgingCriteriaModel:
    """JudgingCriteria ORM model tests."""

    async def test_create_judging_criteria(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/judging-test",
            name="Judging Test",
        )
        db_session.add(hackathon)
        await db_session.flush()

        criteria = JudgingCriteria(
            hackathon_id=hackathon.id,
            name="Innovation",
            weight=40.0,
            description="How innovative is the solution",
        )
        db_session.add(criteria)
        await db_session.flush()

        result = await db_session.execute(
            select(JudgingCriteria).where(
                JudgingCriteria.hackathon_id == hackathon.id
            )
        )
        fetched = result.scalar_one()
        assert fetched.name == "Innovation"
        assert fetched.weight == 40.0

    async def test_judging_criteria_weight_nullable(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/judging-null-weight",
            name="Judging Null Weight",
        )
        db_session.add(hackathon)
        await db_session.flush()

        criteria = JudgingCriteria(
            hackathon_id=hackathon.id,
            name="Creativity",
            weight=None,
        )
        db_session.add(criteria)
        await db_session.flush()

        result = await db_session.execute(
            select(JudgingCriteria).where(
                JudgingCriteria.hackathon_id == hackathon.id
            )
        )
        fetched = result.scalar_one()
        assert fetched.weight is None


class TestScrapeRunModel:
    """ScrapeRun ORM model tests."""

    async def test_create_scrape_run_with_defaults(self, db_session) -> None:
        run = ScrapeRun(
            started_at=datetime(2026, 3, 12, 6, 0, 0, tzinfo=UTC),
            trigger="scheduled",
        )
        db_session.add(run)
        await db_session.flush()

        result = await db_session.execute(
            select(ScrapeRun).where(ScrapeRun.id == run.id)
        )
        fetched = result.scalar_one()
        assert fetched.total_listed == 0
        assert fetched.total_scraped == 0
        assert fetched.total_new == 0
        assert fetched.total_updated == 0
        assert fetched.total_errors == 0
        assert fetched.total_validation_flags == 0
        assert fetched.canary_passed is None
        assert fetched.completed_at is None
        assert fetched.error_details is None
        assert fetched.trigger == "scheduled"

    async def test_scrape_run_with_stats(self, db_session) -> None:
        run = ScrapeRun(
            started_at=datetime(2026, 3, 12, 6, 0, 0, tzinfo=UTC),
            completed_at=datetime(2026, 3, 12, 6, 15, 0, tzinfo=UTC),
            total_listed=72,
            total_scraped=70,
            total_new=5,
            total_updated=60,
            total_errors=2,
            total_validation_flags=8,
            canary_passed=True,
            error_details={"timeout": ["hack-1", "hack-2"]},
            trigger="manual",
        )
        db_session.add(run)
        await db_session.flush()

        result = await db_session.execute(
            select(ScrapeRun).where(ScrapeRun.id == run.id)
        )
        fetched = result.scalar_one()
        assert fetched.total_listed == 72
        assert fetched.total_scraped == 70
        assert fetched.canary_passed is True
        assert fetched.error_details == {"timeout": ["hack-1", "hack-2"]}


class TestHackathonExtendedColumns:
    """Hackathon model extended with Phase 2 metadata columns."""

    async def test_hackathon_new_columns(self, db_session) -> None:
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/extended-test",
            name="Extended Test",
            description_html="<p>Description</p>",
            rules_html="<p>Rules</p>",
            thumbnail_url="https://example.com/thumb.png",
            prize_amount_display="$10,000",
            registrations_count=500,
            submission_count=120,
            themes=["AI", "Healthcare"],
            organization_name="TechCorp",
            submission_period_dates="Jan 15 - Feb 28, 2026",
            data_quality=0,
            changelog=[{"field": "name", "old": "Old Name", "new": "Extended Test"}],
            snapshot_path="data/snapshots/extended-test/2026-03-12/overview.html",
            last_scraped_at=datetime(2026, 3, 12, 6, 0, 0, tzinfo=UTC),
        )
        db_session.add(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = result.scalar_one()
        assert h.description_html == "<p>Description</p>"
        assert h.rules_html == "<p>Rules</p>"
        assert h.thumbnail_url == "https://example.com/thumb.png"
        assert h.prize_amount_display == "$10,000"
        assert h.registrations_count == 500
        assert h.submission_count == 120
        assert h.themes == ["AI", "Healthcare"]
        assert h.organization_name == "TechCorp"
        assert h.submission_period_dates == "Jan 15 - Feb 28, 2026"
        assert h.data_quality == 0
        assert h.changelog == [{"field": "name", "old": "Old Name", "new": "Extended Test"}]
        assert h.snapshot_path is not None
        assert h.last_scraped_at is not None

    async def test_data_quality_bitflag_storage(self, db_session) -> None:
        """DataQualityFlag bitflags store and retrieve correctly."""
        flags = DataQualityFlag.MISSING_PRIZES | DataQualityFlag.MISSING_SPONSORS
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/quality-flag-test",
            name="Quality Flag Test",
            data_quality=int(flags),
        )
        db_session.add(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = result.scalar_one()
        restored = DataQualityFlag(h.data_quality)
        assert restored & DataQualityFlag.MISSING_PRIZES
        assert restored & DataQualityFlag.MISSING_SPONSORS
        assert not (restored & DataQualityFlag.MISSING_TIMELINE)

    async def test_changelog_jsonb_stores_list(self, db_session) -> None:
        """Changelog JSONB column stores and retrieves list of change dicts."""
        changes = [
            {"field": "name", "old": "Old", "new": "New", "at": "2026-03-12T06:00:00Z"},
            {"field": "prize_amount", "old": "$5,000", "new": "$10,000", "at": "2026-03-12T12:00:00Z"},
        ]
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/changelog-test",
            name="Changelog Test",
            changelog=changes,
        )
        db_session.add(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = result.scalar_one()
        assert isinstance(h.changelog, list)
        assert len(h.changelog) == 2
        assert h.changelog[0]["field"] == "name"

    async def test_hackathon_prizes_relationship(self, db_session) -> None:
        """Hackathon.prizes relationship works."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/prizes-rel",
            name="Prizes Relationship",
        )
        db_session.add(hackathon)
        await db_session.flush()

        prize = Prize(hackathon_id=hackathon.id, name="Prize 1")
        db_session.add(prize)
        await db_session.flush()

        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = result.scalar_one()
        # Load the relationship
        await db_session.refresh(h, ["prizes"])
        assert len(h.prizes) == 1
        assert h.prizes[0].name == "Prize 1"


class TestModelImports:
    """All new models are importable from hackeragent.db.models."""

    def test_all_models_importable(self) -> None:
        from hackeragent.db.models import (
            Hackathon,
            HackathonSponsor,
            JudgingCriteria,
            Prize,
            ScrapeRun,
            Sponsor,
            TimelineEvent,
        )
        # Just verify they're the right types
        assert Prize.__tablename__ == "prizes"
        assert Sponsor.__tablename__ == "sponsors"
        assert HackathonSponsor.__tablename__ == "hackathon_sponsors"
        assert TimelineEvent.__tablename__ == "timeline_events"
        assert JudgingCriteria.__tablename__ == "judging_criteria"
        assert ScrapeRun.__tablename__ == "scrape_runs"
