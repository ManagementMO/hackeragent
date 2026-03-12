"""Devpost JSON API client for hackathon listing enumeration.

Uses the undocumented Devpost JSON API at /api/hackathons for fast
discovery of online hackathons. Supports pagination and polite delays.
"""

from __future__ import annotations

import asyncio
import random
from typing import Self

import httpx
import structlog

logger = structlog.get_logger(__name__)


class DevpostAPIClient:
    """Async client for the undocumented Devpost JSON API.

    Usage:
        async with DevpostAPIClient() as client:
            hackathons = await client.list_online_hackathons(status="open")
    """

    BASE_URL = "https://devpost.com/api/hackathons"
    PER_PAGE = 9  # Fixed by Devpost, not configurable

    def __init__(self, delay_range: tuple[float, float] = (1.0, 2.0)) -> None:
        self.delay_range = delay_range
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> Self:
        self._client = httpx.AsyncClient(
            timeout=30.0,
            headers={"Accept": "application/json"},
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client:
            await self._client.aclose()

    async def list_online_hackathons(self, status: str = "open") -> list[dict]:
        """Fetch all online hackathons with the given status.

        Paginates through all pages of the Devpost JSON API.
        Continues until len(results) >= meta.total_count or empty batch.

        Args:
            status: Hackathon status filter ("open" or "upcoming").

        Returns:
            List of hackathon dicts from the API response.

        Raises:
            httpx.HTTPStatusError: On non-200 responses.
        """
        if self._client is None:
            raise RuntimeError("Client not initialized. Use as async context manager.")

        all_hackathons: list[dict] = []
        page = 1

        while True:
            resp = await self._client.get(
                self.BASE_URL,
                params={
                    "status": status,
                    "type": "online",
                    "page": page,
                },
            )
            resp.raise_for_status()
            data = resp.json()

            batch = data["hackathons"]
            meta = data["meta"]
            all_hackathons.extend(batch)

            logger.info(
                "listing_page_fetched",
                status=status,
                page=page,
                batch_size=len(batch),
                total_so_far=len(all_hackathons),
                total_available=meta["total_count"],
            )

            if len(all_hackathons) >= meta["total_count"] or not batch:
                break

            page += 1
            await asyncio.sleep(random.uniform(*self.delay_range))

        return all_hackathons
