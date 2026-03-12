"""Detail page scraping via Playwright.

Navigates to individual hackathon pages, captures raw HTML,
and returns parsed BeautifulSoup objects for downstream extraction.
"""

from __future__ import annotations

import asyncio
import random

import structlog
from bs4 import BeautifulSoup
from playwright.async_api import Page

logger = structlog.get_logger(__name__)


async def scrape_detail_page(
    page: Page,
    url: str,
    delay_range: tuple[float, float] = (2.0, 5.0),
) -> tuple[str, BeautifulSoup]:
    """Navigate to a URL and return raw HTML plus parsed soup.

    Adds a random delay before navigation to avoid rate limiting.
    Waits for networkidle before capturing content.

    Args:
        page: Playwright Page instance.
        url: URL to navigate to.
        delay_range: Min/max seconds to sleep before navigation.

    Returns:
        Tuple of (raw_html_string, BeautifulSoup_object).
    """
    await asyncio.sleep(random.uniform(*delay_range))
    await page.goto(url, wait_until="networkidle", timeout=30000)
    html = await page.content()
    soup = BeautifulSoup(html, "lxml")

    logger.info("detail_page_scraped", url=url, html_length=len(html))

    return html, soup


async def scrape_hackathon_tabs(
    page: Page,
    base_url: str,
    delay_range: tuple[float, float] = (2.0, 5.0),
) -> dict[str, BeautifulSoup]:
    """Navigate to all hackathon tabs and return dict of soups.

    Scrapes the overview page, rules page, and sponsors/prizes page
    for a single hackathon.

    Args:
        page: Playwright Page instance.
        base_url: Base hackathon URL (e.g., "https://hack.devpost.com").
        delay_range: Min/max seconds to sleep between navigations.

    Returns:
        Dict with keys "overview", "rules", "sponsors_prizes",
        each mapping to a BeautifulSoup object.
    """
    # Strip trailing slash for consistent URL construction
    base_url = base_url.rstrip("/")

    tab_urls = {
        "overview": base_url,
        "rules": f"{base_url}/rules",
        "sponsors_prizes": f"{base_url}/details/sponsors",
    }

    results: dict[str, BeautifulSoup] = {}

    for tab_name, tab_url in tab_urls.items():
        await asyncio.sleep(random.uniform(*delay_range))
        await page.goto(tab_url, wait_until="networkidle", timeout=30000)
        html = await page.content()
        results[tab_name] = BeautifulSoup(html, "lxml")

        logger.info(
            "hackathon_tab_scraped",
            tab=tab_name,
            url=tab_url,
            html_length=len(html),
        )

    return results
