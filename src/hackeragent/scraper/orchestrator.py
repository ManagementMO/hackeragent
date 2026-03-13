"""Full scrape pipeline orchestrator.

Wires together listing discovery, detail scraping, parsing, persistence,
canary verification, and statistical validation into a complete scrape run.
Uses PostgreSQL advisory locks to prevent concurrent runs.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import AsyncGenerator

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from hackeragent.config import settings
from hackeragent.db.engine import async_session_factory
from hackeragent.db.models import Hackathon, ScrapeRun
from hackeragent.scraper.browser import BrowserManager
from hackeragent.scraper.canary import verify_canaries
from hackeragent.scraper.client import DevpostAPIClient
from hackeragent.scraper.dedup import upsert_hackathon
from hackeragent.scraper.detail_scraper import scrape_hackathon_tabs
from hackeragent.scraper.listing_scraper import discover_hackathons
from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)
from hackeragent.scraper.parsers import (
    extract_json_ld,
    parse_judging_criteria,
    parse_metadata,
    parse_prizes,
    parse_sponsors,
    parse_timeline,
)
from hackeragent.scraper.snapshots import save_snapshot
from hackeragent.scraper.validator import validate_scrape_run

logger = structlog.get_logger(__name__)

# Fixed advisory lock ID for scrape runs (hash of "scrape_run" truncated)
_ADVISORY_LOCK_ID = 8675309


@asynccontextmanager
async def _get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get an async DB session. Separated for test mocking."""
    async with async_session_factory() as session:
        yield session


async def _try_advisory_lock(session: AsyncSession) -> bool:
    """Try to acquire PostgreSQL advisory lock. Returns True if acquired."""
    result = await session.execute(
        text(f"SELECT pg_try_advisory_lock({_ADVISORY_LOCK_ID})")
    )
    return result.scalar()


async def _release_advisory_lock(session: AsyncSession) -> None:
    """Release PostgreSQL advisory lock."""
    await session.execute(
        text(f"SELECT pg_advisory_unlock({_ADVISORY_LOCK_ID})")
    )


async def run_scrape(trigger: str = "scheduled") -> ScrapeRun | None:
    """Orchestrate a complete scrape cycle.

    1. Acquire advisory lock (return None if already running)
    2. Create ScrapeRun record
    3. Discover hackathons via API
    4. Scrape detail pages for each hackathon
    5. Parse, snapshot, and upsert each hackathon
    6. Run canary verification
    7. Run statistical validation
    8. Update ScrapeRun with final stats

    Args:
        trigger: What initiated the scrape ("scheduled", "manual", "test").

    Returns:
        Completed ScrapeRun record, or None if another scrape is running.
    """
    async with _get_session() as session:
        # Try to acquire advisory lock
        lock_acquired = await _try_advisory_lock(session)
        if not lock_acquired:
            logger.warning("scrape_run_skipped", reason="advisory_lock_held")
            return None

        try:
            return await _execute_scrape(session, trigger)
        finally:
            await _release_advisory_lock(session)


async def _execute_scrape(
    session: AsyncSession, trigger: str
) -> ScrapeRun:
    """Execute the scrape pipeline with an active advisory lock."""
    now = datetime.now(UTC)

    # Create ScrapeRun record
    scrape_run = ScrapeRun(
        started_at=now,
        trigger=trigger,
        total_listed=0,
        total_scraped=0,
        total_new=0,
        total_updated=0,
        total_errors=0,
        total_validation_flags=0,
    )
    session.add(scrape_run)
    await session.flush()

    logger.info("scrape_run_started", run_id=scrape_run.id, trigger=trigger)

    try:
        # Step 1: Discover hackathons via API
        async with DevpostAPIClient() as client:
            listings = await discover_hackathons(client)

        scrape_run.total_listed = len(listings)
        logger.info("scrape_listings_complete", total_listed=len(listings))

        # Step 2: Scrape detail pages and process each hackathon
        scraped_data: dict[str, ScrapedHackathon] = {}
        total_new = 0
        total_updated = 0
        total_errors = 0
        total_flags = 0

        async with BrowserManager() as browser:
            for listing in listings:
                try:
                    result = await _process_hackathon(
                        session, browser, listing
                    )
                    if result is not None:
                        scraped, changes = result
                        url = str(scraped.devpost_url)
                        scraped_data[url] = scraped

                        if changes == ["new_hackathon"]:
                            total_new += 1
                        elif changes:
                            total_updated += 1

                        flags = scraped.compute_quality_flags()
                        if flags:
                            total_flags += 1

                except Exception as exc:
                    total_errors += 1
                    hackathon_url = listing.get("url", "unknown")
                    logger.error(
                        "hackathon_scrape_failed",
                        url=hackathon_url,
                        error=str(exc),
                    )

        # Step 3: Canary verification
        canary_passed, canary_messages = verify_canaries(scraped_data)
        if canary_messages:
            logger.warning(
                "canary_warnings",
                messages=canary_messages,
            )

        # Step 4: Statistical validation
        prev_runs_result = await session.execute(
            select(ScrapeRun)
            .where(ScrapeRun.id != scrape_run.id)
            .order_by(ScrapeRun.started_at.desc())
            .limit(5)
        )
        previous_runs = list(prev_runs_result.scalars().all())

        current_stats = {
            "total_listed": len(listings),
            "total_scraped": len(scraped_data),
            "total_errors": total_errors,
            "total_validation_flags": total_flags,
        }
        validation_warnings = validate_scrape_run(current_stats, previous_runs)

        # Step 5: Update ScrapeRun with final stats
        scrape_run.total_scraped = len(scraped_data)
        scrape_run.total_new = total_new
        scrape_run.total_updated = total_updated
        scrape_run.total_errors = total_errors
        scrape_run.total_validation_flags = total_flags
        scrape_run.canary_passed = canary_passed
        scrape_run.completed_at = datetime.now(UTC)

        if validation_warnings:
            scrape_run.error_details = {
                "validation_warnings": validation_warnings,
            }

        await session.commit()

        logger.info(
            "scrape_run_completed",
            run_id=scrape_run.id,
            total_listed=scrape_run.total_listed,
            total_scraped=scrape_run.total_scraped,
            total_new=total_new,
            total_updated=total_updated,
            total_errors=total_errors,
            canary_passed=canary_passed,
            duration_seconds=(
                scrape_run.completed_at - scrape_run.started_at
            ).total_seconds(),
        )

        return scrape_run

    except Exception as exc:
        # Critical failure -- update ScrapeRun with error
        scrape_run.completed_at = datetime.now(UTC)
        scrape_run.error_details = {"critical_error": str(exc)}
        await session.commit()
        logger.error("scrape_run_failed", error=str(exc))
        raise


async def _process_hackathon(
    session: AsyncSession,
    browser: BrowserManager,
    listing: dict,
) -> tuple[ScrapedHackathon, list[str]] | None:
    """Process a single hackathon: scrape details, parse, persist.

    Args:
        session: Database session.
        browser: Browser manager for detail scraping.
        listing: Hackathon dict from the listing API.

    Returns:
        Tuple of (ScrapedHackathon, changes) or None if skipped.
    """
    url = listing.get("url", "")
    title = listing.get("title", "Unknown")

    if not url:
        logger.warning("hackathon_skipped_no_url", listing=listing)
        return None

    logger.info("processing_hackathon", url=url, title=title)

    # Scrape detail pages
    page = await browser.new_page()
    try:
        tabs = await scrape_hackathon_tabs(page, url)
    finally:
        await page.close()

    # Parse all sections
    overview_soup = tabs.get("overview")
    rules_soup = tabs.get("rules")
    sponsors_soup = tabs.get("sponsors_prizes")

    # Extract JSON-LD for timeline parsing (higher-quality date source)
    json_ld = extract_json_ld(overview_soup) if overview_soup else None

    prizes = parse_prizes(sponsors_soup) if sponsors_soup else []
    sponsors = parse_sponsors(sponsors_soup) if sponsors_soup else []
    timeline = parse_timeline(overview_soup, json_ld) if overview_soup else []
    judging = parse_judging_criteria(overview_soup) if overview_soup else []
    metadata = parse_metadata(overview_soup) if overview_soup else {}

    # Build ScrapedHackathon from API data + parsed detail data
    scraped = ScrapedHackathon(
        devpost_url=url,
        title=title,
        open_state=listing.get("open_state"),
        thumbnail_url=listing.get("thumbnail_url"),
        prize_amount_display=listing.get("prize_amount"),
        registrations_count=listing.get("registrations_count"),
        submission_count=listing.get("submission_count"),
        themes=[
            t["name"] if isinstance(t, dict) and "name" in t else
            str(t) if isinstance(t, dict) else t
            for t in listing.get("themes", [])
        ],
        organization_name=listing.get("organization_name"),
        submission_period_dates=listing.get("submission_period_dates"),
        description_html=metadata.get("description_html"),
        rules_html=str(rules_soup) if rules_soup else None,
        prizes=[
            ScrapedPrize(**p) if isinstance(p, dict) else p for p in prizes
        ],
        sponsors=[
            ScrapedSponsor(**s) if isinstance(s, dict) else s for s in sponsors
        ],
        timeline_events=[
            ScrapedTimelineEvent(**t) if isinstance(t, dict) else t
            for t in timeline
        ],
        judging_criteria=[
            ScrapedJudgingCriteria(**j) if isinstance(j, dict) else j
            for j in judging
        ],
    )

    # Save HTML snapshot
    slug = url.rstrip("/").split("/")[-1]
    if overview_soup:
        snapshot_path = save_snapshot(
            str(overview_soup), slug, settings.snapshot_dir
        )
        scraped = scraped.model_copy(update={"snapshot_path": snapshot_path})

    # Upsert to database
    hackathon, changes = await upsert_hackathon(session, scraped)

    return scraped, changes
