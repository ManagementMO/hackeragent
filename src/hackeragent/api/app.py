"""Minimal FastAPI application skeleton for HackerAgent.

This module establishes the FastAPI app pattern that Phase 10 (Dashboard)
will extend with real routes. Phase 1 provides only the health endpoint
to confirm the application skeleton works.
"""

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from hackeragent.config import settings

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
    yield
    logger.info("HackerAgent shutting down")


app = FastAPI(
    title="HackerAgent",
    version="0.1.0",
    description="Autonomous multi-agent system for hackathon project lifecycle",
    lifespan=lifespan,
)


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
