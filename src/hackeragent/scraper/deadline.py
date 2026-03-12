"""Deadline evaluation for hackathon pipeline eligibility.

Determines whether a hackathon has sufficient remaining time
before its submission deadline to complete the full pipeline
(scrape -> analyze -> ideate -> build -> deploy -> submit).
"""

from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from hackeragent.db.models.timeline_event import TimelineEvent

logger = structlog.get_logger(__name__)


async def get_submission_deadline(
    session: AsyncSession,
    hackathon_id: int,
) -> datetime | None:
    """Get the submission_end deadline for a hackathon.

    Returns the event_date of the TimelineEvent with
    event_type='submission_end', or None if no such event exists.
    """
    result = await session.execute(
        select(TimelineEvent.event_date).where(
            TimelineEvent.hackathon_id == hackathon_id,
            TimelineEvent.event_type == "submission_end",
        )
    )
    return result.scalar_one_or_none()


async def has_sufficient_lead_time(
    session: AsyncSession,
    hackathon_id: int,
    min_hours: int = 48,
) -> bool:
    """Check if a hackathon has enough time remaining to run the pipeline.

    Args:
        session: Async DB session.
        hackathon_id: The hackathon to check.
        min_hours: Minimum hours before submission_end required.
            Default 48h covers the pipeline stages: analyze (~2h),
            ideate (~1h), build (~8h), deploy (~1h), video (~2h),
            submit (~1h) with buffer.

    Returns:
        True if submission_end is at least min_hours from now,
        False if deadline is too soon, already passed, or unknown.
    """
    deadline = await get_submission_deadline(session, hackathon_id)
    if deadline is None:
        logger.warning(
            "no_submission_deadline",
            hackathon_id=hackathon_id,
        )
        return False

    remaining = deadline - datetime.now(UTC)
    remaining_hours = remaining.total_seconds() / 3600

    has_time = remaining_hours >= min_hours
    logger.info(
        "lead_time_check",
        hackathon_id=hackathon_id,
        deadline=deadline.isoformat(),
        remaining_hours=round(remaining_hours, 1),
        min_hours=min_hours,
        eligible=has_time,
    )
    return has_time
