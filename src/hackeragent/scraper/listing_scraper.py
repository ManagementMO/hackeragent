"""Listing page enumeration via the Devpost JSON API.

Discovers hackathons by fetching both "open" and "upcoming" statuses
and merging results with deduplication by URL.
"""

from __future__ import annotations

import structlog

from hackeragent.scraper.client import DevpostAPIClient

logger = structlog.get_logger(__name__)


async def discover_hackathons(client: DevpostAPIClient) -> list[dict]:
    """Fetch both open and upcoming hackathons, merging with dedup.

    Fetches all pages for both "open" and "upcoming" statuses,
    then deduplicates by URL to avoid double-counting hackathons
    that appear in both result sets.

    Args:
        client: An initialized DevpostAPIClient.

    Returns:
        Deduplicated list of hackathon dicts.
    """
    open_hacks = await client.list_online_hackathons(status="open")
    upcoming_hacks = await client.list_online_hackathons(status="upcoming")

    # Deduplicate by URL
    seen_urls: set[str] = set()
    merged: list[dict] = []

    for hackathon in open_hacks + upcoming_hacks:
        url = hackathon.get("url", "")
        if url not in seen_urls:
            seen_urls.add(url)
            merged.append(hackathon)

    logger.info(
        "hackathons_discovered",
        open_count=len(open_hacks),
        upcoming_count=len(upcoming_hacks),
        merged_count=len(merged),
        duplicates_removed=len(open_hacks) + len(upcoming_hacks) - len(merged),
    )

    return merged
