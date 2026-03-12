"""Scraper API routes: manual trigger and health endpoints.

Provides POST /api/scraper/trigger for manual scrape initiation
and GET /api/scraper/health for scrape status monitoring.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks
from sqlalchemy import select

from hackeragent.config import settings
from hackeragent.db.engine import async_session_factory
from hackeragent.db.models import ScrapeRun
from hackeragent.scraper.orchestrator import run_scrape
from hackeragent.scraper.scheduler import get_next_run_time

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/scraper", tags=["scraper"])


async def _get_last_scrape_run() -> ScrapeRun | None:
    """Fetch the most recent ScrapeRun from the database."""
    async with async_session_factory() as session:
        result = await session.execute(
            select(ScrapeRun).order_by(ScrapeRun.started_at.desc()).limit(1)
        )
        return result.scalar_one_or_none()


@router.post("/trigger", status_code=202)
async def trigger_scrape(background_tasks: BackgroundTasks) -> dict[str, str]:
    """Trigger a manual scrape run as a background task.

    Returns 202 Accepted immediately. The scrape runs in the background.
    If another scrape is already running (advisory lock held), the
    background task will exit gracefully.

    Returns:
        {"status": "started", "trigger": "manual"}
    """
    background_tasks.add_task(run_scrape, trigger="manual")
    logger.info("manual_scrape_triggered")
    return {"status": "started", "trigger": "manual"}


@router.get("/health")
async def scraper_health() -> dict[str, Any]:
    """Get scraper health status.

    Returns the last scrape run stats, configured interval, and next
    scheduled run time.

    Returns:
        Dict with last_run, scrape_interval_hours, next_scheduled_run.
    """
    last_run = await _get_last_scrape_run()
    next_run = get_next_run_time()

    last_run_data = None
    if last_run:
        last_run_data = {
            "id": last_run.id,
            "started_at": last_run.started_at.isoformat() if last_run.started_at else None,
            "completed_at": last_run.completed_at.isoformat() if last_run.completed_at else None,
            "trigger": last_run.trigger,
            "total_listed": last_run.total_listed,
            "total_scraped": last_run.total_scraped,
            "total_new": last_run.total_new,
            "total_updated": last_run.total_updated,
            "total_errors": last_run.total_errors,
            "total_validation_flags": last_run.total_validation_flags,
            "canary_passed": last_run.canary_passed,
        }

    return {
        "last_run": last_run_data,
        "scrape_interval_hours": settings.scrape_interval_hours,
        "next_scheduled_run": next_run,
    }
