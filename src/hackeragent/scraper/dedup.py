"""Hackathon upsert with changelog deduplication.

Handles inserting new hackathons and updating existing ones, tracking
field-level changes with timestamps in a JSONB changelog column.
Related records (prizes, sponsors, timeline, judging) are replaced
on each update. Sponsors use get-or-create to prevent duplicates.
"""

from __future__ import annotations

from datetime import UTC, datetime

import structlog
from sqlalchemy import delete, select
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
from hackeragent.scraper.models import ScrapedHackathon

logger = structlog.get_logger(__name__)

# Fields to compare between scraped and existing hackathon records.
# Mapping: scraped model field name -> Hackathon ORM column name
_COMPARABLE_FIELDS: dict[str, str] = {
    "title": "name",
    "description_html": "description_html",
    "rules_html": "rules_html",
    "thumbnail_url": "thumbnail_url",
    "prize_amount_display": "prize_amount_display",
    "registrations_count": "registrations_count",
    "submission_count": "submission_count",
    "themes": "themes",
    "organization_name": "organization_name",
    "submission_period_dates": "submission_period_dates",
}


async def upsert_hackathon(
    session: AsyncSession, scraped: ScrapedHackathon
) -> tuple[Hackathon, list[str]]:
    """Insert or update a hackathon from scraped data.

    If no existing record found by devpost_url, creates a new Hackathon
    with status=DISCOVERED. If existing, compares fields and records changes
    in the changelog JSONB column.

    Args:
        session: Async database session.
        scraped: Validated scraped hackathon data.

    Returns:
        Tuple of (Hackathon ORM instance, list of change descriptions).
        For new hackathons, changes is ["new_hackathon"].
        For updates, changes is a list like ["name: 'old' -> 'new'", ...].
        For no-change updates, changes is [].
    """
    devpost_url = str(scraped.devpost_url)
    now = datetime.now(UTC)

    # Look up existing record
    result = await session.execute(
        select(Hackathon).where(Hackathon.devpost_url == devpost_url)
    )
    existing = result.scalar_one_or_none()

    if existing is None:
        return await _insert_new(session, scraped, devpost_url, now)
    else:
        return await _update_existing(session, existing, scraped, now)


async def _insert_new(
    session: AsyncSession,
    scraped: ScrapedHackathon,
    devpost_url: str,
    now: datetime,
) -> tuple[Hackathon, list[str]]:
    """Create a new hackathon record from scraped data."""
    hackathon = Hackathon(
        devpost_url=devpost_url,
        name=scraped.title,
        status=PipelineState.DISCOVERED,
        description_html=scraped.description_html,
        rules_html=scraped.rules_html,
        thumbnail_url=scraped.thumbnail_url,
        prize_amount_display=scraped.prize_amount_display,
        registrations_count=scraped.registrations_count,
        submission_count=scraped.submission_count,
        themes=scraped.themes if scraped.themes else None,
        organization_name=scraped.organization_name,
        submission_period_dates=scraped.submission_period_dates,
        data_quality=scraped.compute_quality_flags(),
        last_scraped_at=now,
        snapshot_path=scraped.snapshot_path,
        changelog=[],
    )
    session.add(hackathon)
    await session.flush()

    # Create related records
    await upsert_related_records(session, hackathon.id, scraped)
    await session.commit()

    logger.info(
        "hackathon_created",
        devpost_url=devpost_url,
        name=scraped.title,
        data_quality=hackathon.data_quality,
    )

    return hackathon, ["new_hackathon"]


async def _update_existing(
    session: AsyncSession,
    existing: Hackathon,
    scraped: ScrapedHackathon,
    now: datetime,
) -> tuple[Hackathon, list[str]]:
    """Compare fields and update existing hackathon, recording changes."""
    changes: list[str] = []

    for scraped_field, db_field in _COMPARABLE_FIELDS.items():
        new_val = getattr(scraped, scraped_field)
        old_val = getattr(existing, db_field)

        # Normalize for comparison
        if scraped_field == "title":
            # ScrapedHackathon uses "title", Hackathon uses "name"
            pass

        if _values_differ(old_val, new_val):
            old_repr = repr(old_val) if old_val is not None else "None"
            new_repr = repr(new_val) if new_val is not None else "None"
            changes.append(f"{db_field}: {old_repr} -> {new_repr}")
            setattr(existing, db_field, new_val)

    # Always update quality flags and last_scraped_at
    existing.data_quality = scraped.compute_quality_flags()
    existing.last_scraped_at = now
    existing.snapshot_path = scraped.snapshot_path or existing.snapshot_path

    # Record changes in changelog if any
    if changes:
        changelog = existing.changelog or []
        changelog.append(
            {
                "timestamp": now.isoformat(),
                "changes": changes,
            }
        )
        existing.changelog = changelog

    # Replace related records
    await upsert_related_records(session, existing.id, scraped)
    await session.commit()

    if changes:
        logger.info(
            "hackathon_updated",
            devpost_url=existing.devpost_url,
            changes_count=len(changes),
            changes=changes,
        )
    else:
        logger.debug(
            "hackathon_unchanged",
            devpost_url=existing.devpost_url,
        )

    return existing, changes


def _values_differ(old_val: object, new_val: object) -> bool:
    """Compare two values for meaningful difference."""
    # Treat None and empty list as equivalent for list fields
    if old_val is None and new_val == []:
        return False
    if old_val == [] and new_val is None:
        return False
    return old_val != new_val


async def upsert_related_records(
    session: AsyncSession, hackathon_id: int, scraped: ScrapedHackathon
) -> None:
    """Replace prizes, timeline events, judging criteria, and upsert sponsors.

    Deletes existing related records and inserts new ones from scraped data.
    For sponsors, uses get-or-create to prevent duplicate Sponsor rows.

    Args:
        session: Async database session.
        hackathon_id: ID of the parent hackathon.
        scraped: Validated scraped data containing related records.
    """
    # Delete existing related records (not sponsors -- they are global)
    await session.execute(
        delete(Prize).where(Prize.hackathon_id == hackathon_id)
    )
    await session.execute(
        delete(TimelineEvent).where(TimelineEvent.hackathon_id == hackathon_id)
    )
    await session.execute(
        delete(JudgingCriteria).where(JudgingCriteria.hackathon_id == hackathon_id)
    )
    await session.execute(
        delete(HackathonSponsor).where(HackathonSponsor.hackathon_id == hackathon_id)
    )

    # Insert prizes
    for sp in scraped.prizes:
        prize = Prize(
            hackathon_id=hackathon_id,
            name=sp.name,
            amount_text=sp.amount,
            amount_numeric=sp.amount_numeric,
            sponsor_name=sp.sponsor_name,
            category=sp.category,
        )
        session.add(prize)

    # Insert timeline events
    for st in scraped.timeline_events:
        event = TimelineEvent(
            hackathon_id=hackathon_id,
            event_type=st.event_type,
            event_date=st.event_date,
            raw_text=st.raw_text,
        )
        session.add(event)

    # Insert judging criteria
    for sj in scraped.judging_criteria:
        criteria = JudgingCriteria(
            hackathon_id=hackathon_id,
            name=sj.name,
            weight=sj.weight,
            description=sj.description,
        )
        session.add(criteria)

    # Upsert sponsors (get-or-create Sponsor, then create HackathonSponsor link)
    for ss in scraped.sponsors:
        sponsor = await _get_or_create_sponsor(session, ss.name, ss.logo_url)
        link = HackathonSponsor(
            hackathon_id=hackathon_id,
            sponsor_id=sponsor.id,
            tier=ss.tier,
            required_tech=ss.required_tech if ss.required_tech else None,
        )
        session.add(link)

    await session.flush()


async def _get_or_create_sponsor(
    session: AsyncSession, name: str, logo_url: str | None = None
) -> Sponsor:
    """Get existing sponsor by name or create a new one.

    Args:
        session: Async database session.
        name: Sponsor name (unique constraint).
        logo_url: Optional logo URL.

    Returns:
        Sponsor ORM instance.
    """
    result = await session.execute(
        select(Sponsor).where(Sponsor.name == name)
    )
    sponsor = result.scalar_one_or_none()

    if sponsor is None:
        sponsor = Sponsor(name=name, logo_url=logo_url)
        session.add(sponsor)
        await session.flush()
    elif logo_url and not sponsor.logo_url:
        # Update logo if we have one now but didn't before
        sponsor.logo_url = logo_url

    return sponsor
