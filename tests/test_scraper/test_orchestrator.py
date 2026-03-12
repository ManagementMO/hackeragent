"""Tests for scrape orchestrator pipeline."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from hackeragent.scraper.orchestrator import run_scrape


@pytest.fixture
def mock_listing_data():
    """Sample listing API response data."""
    return [
        {
            "url": "https://test-hack-1.devpost.com",
            "title": "Test Hack 1",
            "open_state": "open",
            "thumbnail_url": "https://example.com/1.png",
            "prize_amount": "$5,000",
            "registrations_count": 100,
            "submission_count": 50,
        },
        {
            "url": "https://test-hack-2.devpost.com",
            "title": "Test Hack 2",
            "open_state": "upcoming",
            "thumbnail_url": "https://example.com/2.png",
            "prize_amount": "$10,000",
            "registrations_count": 200,
            "submission_count": 0,
        },
    ]


@pytest.fixture
def mock_tab_soups():
    """Mock BeautifulSoup objects for hackathon tabs."""
    from bs4 import BeautifulSoup

    return {
        "overview": BeautifulSoup("<html><body>Overview</body></html>", "lxml"),
        "rules": BeautifulSoup("<html><body>Rules</body></html>", "lxml"),
        "sponsors_prizes": BeautifulSoup(
            "<html><body>Sponsors</body></html>", "lxml"
        ),
    }


class TestRunScrape:
    """Tests for the full scrape orchestration pipeline."""

    @pytest.mark.asyncio
    async def test_run_scrape_creates_scrape_run_record(
        self, db_session, mock_listing_data, mock_tab_soups
    ):
        """run_scrape should create a ScrapeRun with stats."""
        with (
            patch(
                "hackeragent.scraper.orchestrator.DevpostAPIClient"
            ) as mock_client_cls,
            patch(
                "hackeragent.scraper.orchestrator.BrowserManager"
            ) as mock_browser_cls,
            patch(
                "hackeragent.scraper.orchestrator.discover_hackathons",
                new_callable=AsyncMock,
                return_value=mock_listing_data,
            ),
            patch(
                "hackeragent.scraper.orchestrator.scrape_hackathon_tabs",
                new_callable=AsyncMock,
                return_value=mock_tab_soups,
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_prizes",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_sponsors",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_timeline",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_judging_criteria",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_metadata",
                return_value={},
            ),
            patch(
                "hackeragent.scraper.orchestrator.save_snapshot",
                return_value="/tmp/snapshot.html",
            ),
            patch(
                "hackeragent.scraper.orchestrator.verify_canaries",
                return_value=(True, []),
            ),
            patch(
                "hackeragent.scraper.orchestrator.validate_scrape_run",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator._get_session",
                return_value=_async_context_manager(db_session),
            ),
            patch(
                "hackeragent.scraper.orchestrator._try_advisory_lock",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "hackeragent.scraper.orchestrator._release_advisory_lock",
                new_callable=AsyncMock,
            ),
        ):
            # Setup mock client and browser
            mock_client = AsyncMock()
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            mock_page = AsyncMock()
            mock_browser = AsyncMock()
            mock_browser.new_page = AsyncMock(return_value=mock_page)
            mock_browser_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_browser
            )
            mock_browser_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            scrape_run = await run_scrape(trigger="test")

            assert scrape_run is not None
            assert scrape_run.trigger == "test"
            assert scrape_run.total_listed == 2
            assert scrape_run.completed_at is not None

    @pytest.mark.asyncio
    async def test_run_scrape_handles_per_hackathon_errors(
        self, db_session, mock_tab_soups
    ):
        """Errors on individual hackathons should be caught; others continue."""
        listing_data = [
            {
                "url": "https://good-hack.devpost.com",
                "title": "Good Hack",
            },
            {
                "url": "https://bad-hack.devpost.com",
                "title": "Bad Hack",
            },
        ]

        call_count = 0

        async def mock_scrape_tabs(page, base_url):
            nonlocal call_count
            call_count += 1
            if "bad-hack" in base_url:
                raise RuntimeError("Simulated scrape failure")
            return mock_tab_soups

        with (
            patch(
                "hackeragent.scraper.orchestrator.DevpostAPIClient"
            ) as mock_client_cls,
            patch(
                "hackeragent.scraper.orchestrator.BrowserManager"
            ) as mock_browser_cls,
            patch(
                "hackeragent.scraper.orchestrator.discover_hackathons",
                new_callable=AsyncMock,
                return_value=listing_data,
            ),
            patch(
                "hackeragent.scraper.orchestrator.scrape_hackathon_tabs",
                side_effect=mock_scrape_tabs,
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_prizes",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_sponsors",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_timeline",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_judging_criteria",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator.parse_metadata",
                return_value={},
            ),
            patch(
                "hackeragent.scraper.orchestrator.save_snapshot",
                return_value="/tmp/snapshot.html",
            ),
            patch(
                "hackeragent.scraper.orchestrator.verify_canaries",
                return_value=(True, []),
            ),
            patch(
                "hackeragent.scraper.orchestrator.validate_scrape_run",
                return_value=[],
            ),
            patch(
                "hackeragent.scraper.orchestrator._get_session",
                return_value=_async_context_manager(db_session),
            ),
            patch(
                "hackeragent.scraper.orchestrator._try_advisory_lock",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "hackeragent.scraper.orchestrator._release_advisory_lock",
                new_callable=AsyncMock,
            ),
        ):
            mock_client = AsyncMock()
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            mock_page = AsyncMock()
            mock_browser = AsyncMock()
            mock_browser.new_page = AsyncMock(return_value=mock_page)
            mock_browser_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_browser
            )
            mock_browser_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            scrape_run = await run_scrape(trigger="test")

            assert scrape_run.total_errors >= 1
            # Good hack should still have been processed
            assert scrape_run.total_scraped >= 1

    @pytest.mark.asyncio
    async def test_advisory_lock_prevents_concurrent_runs(self, db_session):
        """When advisory lock is not acquired, run_scrape should return None."""
        with (
            patch(
                "hackeragent.scraper.orchestrator._get_session",
                return_value=_async_context_manager(db_session),
            ),
            patch(
                "hackeragent.scraper.orchestrator._try_advisory_lock",
                new_callable=AsyncMock,
                return_value=False,
            ),
        ):
            result = await run_scrape(trigger="test")
            assert result is None


class _AsyncContextManager:
    """Helper to wrap a value as an async context manager."""

    def __init__(self, value):
        self.value = value

    async def __aenter__(self):
        return self.value

    async def __aexit__(self, *args):
        pass


def _async_context_manager(value):
    """Create a simple async context manager wrapping a value."""
    return _AsyncContextManager(value)
