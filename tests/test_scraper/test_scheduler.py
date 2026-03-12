"""Tests for APScheduler integration and FastAPI scraper endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from hackeragent.api.app import app


class TestSchedulerSetup:
    """Tests for APScheduler configuration."""

    def test_setup_scheduler_creates_interval_job(self):
        """setup_scheduler should register a scrape job with interval trigger."""
        from hackeragent.scraper.scheduler import setup_scheduler

        scheduler = setup_scheduler()
        jobs = scheduler.get_jobs()
        assert len(jobs) >= 1

        scrape_job = None
        for job in jobs:
            if job.id == "devpost_scraper":
                scrape_job = job
                break

        assert scrape_job is not None
        assert scrape_job.trigger.__class__.__name__ == "IntervalTrigger"


class TestScraperEndpoints:
    """Tests for scraper API endpoints."""

    def test_trigger_endpoint_returns_202(self):
        """POST /api/scraper/trigger should return 202 Accepted."""
        with (
            patch(
                "hackeragent.api.routes.scraper.run_scrape",
                new_callable=AsyncMock,
            ) as mock_run,
        ):
            client = TestClient(app, raise_server_exceptions=False)
            response = client.post("/api/scraper/trigger")
            assert response.status_code == 202
            data = response.json()
            assert data["status"] == "started"
            assert data["trigger"] == "manual"

    def test_health_endpoint_returns_null_last_run(self):
        """GET /api/scraper/health should return null last_run when no runs exist."""
        with (
            patch(
                "hackeragent.api.routes.scraper._get_last_scrape_run",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch(
                "hackeragent.api.routes.scraper.get_next_run_time",
                return_value=None,
            ),
        ):
            client = TestClient(app, raise_server_exceptions=False)
            response = client.get("/api/scraper/health")
            assert response.status_code == 200
            data = response.json()
            assert data["last_run"] is None
            assert "scrape_interval_hours" in data
            assert "next_scheduled_run" in data
