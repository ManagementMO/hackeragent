"""Tests for the listing scraper and DevpostAPIClient."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> dict:
    """Load a JSON fixture file."""
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)


def _make_response(data: dict, status_code: int = 200) -> httpx.Response:
    """Create a mock httpx.Response with JSON data."""
    return httpx.Response(
        status_code=status_code,
        json=data,
        request=httpx.Request("GET", "https://devpost.com/api/hackathons"),
    )


class TestDevpostAPIClient:
    """Tests for DevpostAPIClient."""

    @pytest.mark.asyncio
    async def test_list_online_hackathons_single_page(self):
        """Single page response returns all hackathons."""
        from hackeragent.scraper.client import DevpostAPIClient

        fixture = _load_fixture("listing_response.json")

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            # Mock the internal httpx client
            mock_response = _make_response(fixture)
            client._client = AsyncMock()
            client._client.get = AsyncMock(return_value=mock_response)

            result = await client.list_online_hackathons(status="open")

        assert len(result) == 2
        assert result[0]["title"] == "AI Innovation Challenge 2026"
        assert result[1]["title"] == "Green Tech Hackathon"

    @pytest.mark.asyncio
    async def test_list_online_hackathons_pagination(self):
        """Multi-page response paginates correctly."""
        from hackeragent.scraper.client import DevpostAPIClient

        # Page 1: 2 hackathons, total_count=4
        page1 = {
            "hackathons": [
                {"id": 1, "title": "Hack A", "url": "https://a.devpost.com"},
                {"id": 2, "title": "Hack B", "url": "https://b.devpost.com"},
            ],
            "meta": {"total_count": 4, "per_page": 2, "fuzzy": False},
        }
        # Page 2: 2 more hackathons
        page2 = {
            "hackathons": [
                {"id": 3, "title": "Hack C", "url": "https://c.devpost.com"},
                {"id": 4, "title": "Hack D", "url": "https://d.devpost.com"},
            ],
            "meta": {"total_count": 4, "per_page": 2, "fuzzy": False},
        }

        responses = [_make_response(page1), _make_response(page2)]

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(side_effect=responses)

            result = await client.list_online_hackathons(status="open")

        assert len(result) == 4
        assert result[0]["title"] == "Hack A"
        assert result[3]["title"] == "Hack D"
        # Should have made 2 GET calls
        assert client._client.get.call_count == 2

    @pytest.mark.asyncio
    async def test_list_online_hackathons_empty_response(self):
        """Empty response returns empty list."""
        from hackeragent.scraper.client import DevpostAPIClient

        empty_data = {
            "hackathons": [],
            "meta": {"total_count": 0, "per_page": 9, "fuzzy": False},
        }

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(return_value=_make_response(empty_data))

            result = await client.list_online_hackathons(status="open")

        assert result == []

    @pytest.mark.asyncio
    async def test_list_online_hackathons_stops_on_empty_batch(self):
        """Stops paginating when an empty batch is returned."""
        from hackeragent.scraper.client import DevpostAPIClient

        page1 = {
            "hackathons": [
                {"id": 1, "title": "Hack A", "url": "https://a.devpost.com"},
            ],
            "meta": {"total_count": 10, "per_page": 1, "fuzzy": False},
        }
        page2_empty = {
            "hackathons": [],
            "meta": {"total_count": 10, "per_page": 1, "fuzzy": False},
        }

        responses = [_make_response(page1), _make_response(page2_empty)]

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(side_effect=responses)

            result = await client.list_online_hackathons(status="open")

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_client_is_async_context_manager(self):
        """DevpostAPIClient works as an async context manager."""
        from hackeragent.scraper.client import DevpostAPIClient

        client = DevpostAPIClient()
        async with client as c:
            assert c is client
            assert c._client is not None
        # After exit, client should be closed
        assert client._client is not None  # reference remains, but client is closed

    @pytest.mark.asyncio
    async def test_list_raises_on_http_error(self):
        """Raises on non-200 status codes."""
        from hackeragent.scraper.client import DevpostAPIClient

        error_response = httpx.Response(
            status_code=429,
            text="Too Many Requests",
            request=httpx.Request("GET", "https://devpost.com/api/hackathons"),
        )

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(return_value=error_response)

            with pytest.raises(httpx.HTTPStatusError):
                await client.list_online_hackathons(status="open")


class TestDiscoverHackathons:
    """Tests for the discover_hackathons function."""

    @pytest.mark.asyncio
    async def test_discover_merges_open_and_upcoming(self):
        """discover_hackathons fetches both open and upcoming, merges results."""
        from hackeragent.scraper.listing_scraper import discover_hackathons

        open_data = {
            "hackathons": [
                {"id": 1, "title": "Open A", "url": "https://a.devpost.com"},
            ],
            "meta": {"total_count": 1, "per_page": 9, "fuzzy": False},
        }
        upcoming_data = {
            "hackathons": [
                {"id": 2, "title": "Upcoming B", "url": "https://b.devpost.com"},
            ],
            "meta": {"total_count": 1, "per_page": 9, "fuzzy": False},
        }

        responses = [_make_response(open_data), _make_response(upcoming_data)]

        from hackeragent.scraper.client import DevpostAPIClient

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(side_effect=responses)

            result = await discover_hackathons(client)

        assert len(result) == 2
        titles = {h["title"] for h in result}
        assert "Open A" in titles
        assert "Upcoming B" in titles

    @pytest.mark.asyncio
    async def test_discover_deduplicates_by_url(self):
        """Duplicate hackathons (same URL) are deduplicated."""
        from hackeragent.scraper.listing_scraper import discover_hackathons

        same_hack = {"id": 1, "title": "Shared", "url": "https://shared.devpost.com"}
        open_data = {
            "hackathons": [same_hack],
            "meta": {"total_count": 1, "per_page": 9, "fuzzy": False},
        }
        upcoming_data = {
            "hackathons": [same_hack],
            "meta": {"total_count": 1, "per_page": 9, "fuzzy": False},
        }

        responses = [_make_response(open_data), _make_response(upcoming_data)]

        from hackeragent.scraper.client import DevpostAPIClient

        async with DevpostAPIClient(delay_range=(0.0, 0.0)) as client:
            client._client = AsyncMock()
            client._client.get = AsyncMock(side_effect=responses)

            result = await discover_hackathons(client)

        assert len(result) == 1
        assert result[0]["title"] == "Shared"
