"""Tests for hackathon upsert with changelog deduplication."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from hackeragent.db.models import (
    Hackathon,
    HackathonSponsor,
    JudgingCriteria,
    PipelineState,
    Prize,
    Sponsor,
    TimelineEvent,
)
from hackeragent.scraper.dedup import upsert_hackathon, upsert_related_records
from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)


@pytest.fixture
def sample_scraped() -> ScrapedHackathon:
    """A complete scraped hackathon for testing upsert."""
    return ScrapedHackathon(
        devpost_url="https://test-hack.devpost.com",
        title="Test Hackathon",
        description_html="<p>Test description</p>",
        rules_html="<p>Test rules</p>",
        thumbnail_url="https://example.com/thumb.png",
        prize_amount_display="$10,000",
        registrations_count=500,
        submission_count=120,
        themes=["AI", "Healthcare"],
        organization_name="TestCorp",
        submission_period_dates="Jan 15 - Feb 28, 2026",
        prizes=[
            ScrapedPrize(
                name="Grand Prize",
                amount="$5,000",
                amount_numeric=5000.0,
                sponsor_name="TestCorp",
                category="grand",
            ),
        ],
        sponsors=[
            ScrapedSponsor(
                name="TestCorp",
                logo_url="https://example.com/logo.png",
                tier="gold",
                required_tech=["API v2"],
            ),
        ],
        timeline_events=[
            ScrapedTimelineEvent(
                event_type="submission_start",
                event_date=datetime(2026, 1, 15, tzinfo=UTC),
                raw_text="Jan 15, 2026",
            ),
        ],
        judging_criteria=[
            ScrapedJudgingCriteria(
                name="Innovation",
                weight=40.0,
                description="How innovative",
            ),
        ],
        snapshot_path="data/snapshots/test-hack/2026-01-15/overview.html",
    )


class TestUpsertNewHackathon:
    """Tests for inserting a new hackathon via upsert."""

    @pytest.mark.asyncio
    async def test_new_hackathon_created_with_discovered_status(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """New hackathon should be created with DISCOVERED status."""
        hackathon, changes = await upsert_hackathon(db_session, sample_scraped)

        assert hackathon.id is not None
        assert hackathon.status == PipelineState.DISCOVERED
        assert hackathon.name == "Test Hackathon"

    @pytest.mark.asyncio
    async def test_new_hackathon_has_all_fields_set(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """New hackathon should have all fields from scraped data."""
        hackathon, changes = await upsert_hackathon(db_session, sample_scraped)

        assert hackathon.devpost_url == "https://test-hack.devpost.com/"
        assert hackathon.description_html == "<p>Test description</p>"
        assert hackathon.rules_html == "<p>Test rules</p>"
        assert hackathon.thumbnail_url == "https://example.com/thumb.png"
        assert hackathon.prize_amount_display == "$10,000"
        assert hackathon.registrations_count == 500
        assert hackathon.submission_count == 120
        assert hackathon.themes == ["AI", "Healthcare"]
        assert hackathon.organization_name == "TestCorp"
        assert hackathon.snapshot_path is not None

    @pytest.mark.asyncio
    async def test_new_hackathon_returns_new_hackathon_change(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """New hackathon insert should return ["new_hackathon"] as changes."""
        _, changes = await upsert_hackathon(db_session, sample_scraped)
        assert changes == ["new_hackathon"]

    @pytest.mark.asyncio
    async def test_new_hackathon_has_data_quality_flags(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """data_quality should be computed from scraped data."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)
        assert hackathon.data_quality == sample_scraped.compute_quality_flags()

    @pytest.mark.asyncio
    async def test_new_hackathon_has_last_scraped_at(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """last_scraped_at should be set to approximately now."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)
        assert hackathon.last_scraped_at is not None
        # Should be within last 10 seconds
        diff = (datetime.now(UTC) - hackathon.last_scraped_at).total_seconds()
        assert diff < 10


class TestUpsertExistingHackathon:
    """Tests for updating an existing hackathon via upsert."""

    @pytest.mark.asyncio
    async def test_update_detects_field_changes(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Updating an existing hackathon should detect changed fields."""
        # Insert first
        await upsert_hackathon(db_session, sample_scraped)

        # Modify and upsert again
        updated = sample_scraped.model_copy(update={"title": "Updated Title"})
        hackathon, changes = await upsert_hackathon(db_session, updated)

        assert hackathon.name == "Updated Title"
        assert any("name:" in c for c in changes)

    @pytest.mark.asyncio
    async def test_update_records_changelog_with_timestamp(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Changelog should include timestamp and changes list."""
        await upsert_hackathon(db_session, sample_scraped)

        updated = sample_scraped.model_copy(
            update={"title": "Updated Title", "registrations_count": 600}
        )
        hackathon, _ = await upsert_hackathon(db_session, updated)

        assert hackathon.changelog is not None
        assert len(hackathon.changelog) >= 1
        entry = hackathon.changelog[-1]
        assert "timestamp" in entry
        assert "changes" in entry
        assert len(entry["changes"]) >= 1

    @pytest.mark.asyncio
    async def test_no_change_update_returns_empty_changes(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Re-upserting identical data should produce empty changes list."""
        await upsert_hackathon(db_session, sample_scraped)
        _, changes = await upsert_hackathon(db_session, sample_scraped)
        assert changes == []

    @pytest.mark.asyncio
    async def test_update_preserves_existing_status(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Upsert should not change the pipeline status of existing hackathons."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)
        original_status = hackathon.status

        updated = sample_scraped.model_copy(update={"title": "Updated Title"})
        hackathon, _ = await upsert_hackathon(db_session, updated)
        assert hackathon.status == original_status


class TestUpsertRelatedRecords:
    """Tests for prize, sponsor, timeline, judging upsert."""

    @pytest.mark.asyncio
    async def test_prizes_created_for_new_hackathon(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Prizes should be created for new hackathon."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)

        result = await db_session.execute(
            select(Prize).where(Prize.hackathon_id == hackathon.id)
        )
        prizes = result.scalars().all()
        assert len(prizes) == 1
        assert prizes[0].name == "Grand Prize"

    @pytest.mark.asyncio
    async def test_prizes_replaced_on_update(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Old prizes should be deleted and new ones inserted on update."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)

        # Update with different prizes
        updated = sample_scraped.model_copy(
            update={
                "prizes": [
                    ScrapedPrize(name="New Prize A", amount="$1,000", amount_numeric=1000.0),
                    ScrapedPrize(name="New Prize B", amount="$500", amount_numeric=500.0),
                ]
            }
        )
        await upsert_hackathon(db_session, updated)

        result = await db_session.execute(
            select(Prize).where(Prize.hackathon_id == hackathon.id)
        )
        prizes = result.scalars().all()
        assert len(prizes) == 2
        prize_names = {p.name for p in prizes}
        assert "New Prize A" in prize_names
        assert "New Prize B" in prize_names
        assert "Grand Prize" not in prize_names

    @pytest.mark.asyncio
    async def test_sponsor_get_or_create_reuses_existing(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Same sponsor name across hackathons should reuse Sponsor row."""
        # Insert first hackathon with TestCorp sponsor
        await upsert_hackathon(db_session, sample_scraped)

        # Insert second hackathon with same sponsor name
        second = ScrapedHackathon(
            devpost_url="https://other-hack.devpost.com",
            title="Other Hackathon",
            sponsors=[
                ScrapedSponsor(name="TestCorp", tier="silver"),
            ],
        )
        await upsert_hackathon(db_session, second)

        # Should only have one Sponsor row for "TestCorp"
        result = await db_session.execute(
            select(Sponsor).where(Sponsor.name == "TestCorp")
        )
        sponsors = result.scalars().all()
        assert len(sponsors) == 1

    @pytest.mark.asyncio
    async def test_timeline_events_created(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Timeline events should be created with correct data."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)

        result = await db_session.execute(
            select(TimelineEvent).where(TimelineEvent.hackathon_id == hackathon.id)
        )
        events = result.scalars().all()
        assert len(events) == 1
        assert events[0].event_type == "submission_start"

    @pytest.mark.asyncio
    async def test_judging_criteria_created(
        self, db_session: AsyncSession, sample_scraped: ScrapedHackathon
    ):
        """Judging criteria should be created with correct data."""
        hackathon, _ = await upsert_hackathon(db_session, sample_scraped)

        result = await db_session.execute(
            select(JudgingCriteria).where(
                JudgingCriteria.hackathon_id == hackathon.id
            )
        )
        criteria = result.scalars().all()
        assert len(criteria) == 1
        assert criteria[0].name == "Innovation"
        assert criteria[0].weight == 40.0
