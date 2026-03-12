"""APScheduler setup for periodic scraping.

Configures an AsyncIOScheduler that triggers the scrape orchestrator
on a configurable interval (default every 6 hours). Integrates with
FastAPI lifespan for startup/shutdown.
"""

from __future__ import annotations

import asyncio

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from hackeragent.config import settings

logger = structlog.get_logger(__name__)

# Module-level scheduler instance
scheduler = AsyncIOScheduler()


def _run_scrape_wrapper() -> None:
    """Wrapper to call async run_scrape from APScheduler.

    APScheduler's AsyncIOScheduler runs jobs as coroutines, but we need
    to import lazily to avoid circular imports.
    """
    from hackeragent.scraper.orchestrator import run_scrape

    loop = asyncio.get_event_loop()
    loop.create_task(run_scrape(trigger="scheduled"))


def setup_scheduler() -> AsyncIOScheduler:
    """Configure the APScheduler with scrape job.

    Registers the scrape orchestrator as an interval job with
    max_instances=1 to prevent overlapping runs (in addition to
    the advisory lock in the orchestrator).

    Returns:
        Configured AsyncIOScheduler (not yet started).
    """
    from hackeragent.scraper.orchestrator import run_scrape

    scheduler.add_job(
        run_scrape,
        trigger=IntervalTrigger(hours=settings.scrape_interval_hours),
        id="devpost_scraper",
        replace_existing=True,
        max_instances=1,
        kwargs={"trigger": "scheduled"},
    )

    logger.info(
        "scheduler_configured",
        interval_hours=settings.scrape_interval_hours,
        job_id="devpost_scraper",
    )

    return scheduler


def get_next_run_time() -> str | None:
    """Get the next scheduled run time for the scrape job.

    Returns:
        ISO format datetime string, or None if no job scheduled.
    """
    job = scheduler.get_job("devpost_scraper")
    if job and job.next_run_time:
        return job.next_run_time.isoformat()
    return None
