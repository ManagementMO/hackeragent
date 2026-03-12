"""FastAPI application for HackerAgent.

Includes the scraper API routes and APScheduler integration for
periodic scraping. The scheduler starts with the application lifespan
and shuts down gracefully on exit.
"""

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from hackeragent.api.routes.scraper import router as scraper_router
from hackeragent.config import settings
from hackeragent.scraper.scheduler import setup_scheduler

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown events."""
    logger.info(
        "HackerAgent starting up | environment=%s debug=%s llm_model=%s",
        settings.environment,
        settings.debug,
        settings.llm_default_model,
    )

    # Start APScheduler for periodic scraping
    scheduler = setup_scheduler()
    scheduler.start()
    logger.info(
        "Scheduler started | interval=%dh",
        settings.scrape_interval_hours,
    )

    yield

    # Shutdown scheduler
    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")
    logger.info("HackerAgent shutting down")


app = FastAPI(
    title="HackerAgent",
    version="0.1.0",
    description="Autonomous multi-agent system for hackathon project lifecycle",
    lifespan=lifespan,
)

# Include scraper routes
app.include_router(scraper_router)


@app.get("/health")
async def health_check() -> dict[str, Any]:
    """Health check endpoint.

    Returns application status and current environment.
    Used by monitoring, load balancers, and Docker healthchecks.
    """
    return {
        "status": "ok",
        "environment": settings.environment,
    }
