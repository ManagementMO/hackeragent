"""Scraper package for Devpost hackathon discovery.

Provides Pydantic validation models for scraped data, CSS selectors
for Devpost page parsing, API client, browser management, scrapers,
and snapshot storage.
"""

from hackeragent.scraper.client import DevpostAPIClient
from hackeragent.scraper.browser import BrowserManager
from hackeragent.scraper.detail_scraper import scrape_detail_page, scrape_hackathon_tabs
from hackeragent.scraper.listing_scraper import discover_hackathons
from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)
from hackeragent.scraper.selectors import DevpostSelectors
from hackeragent.scraper.snapshots import load_snapshot, save_snapshot

__all__ = [
    "BrowserManager",
    "DevpostAPIClient",
    "DevpostSelectors",
    "ScrapedHackathon",
    "ScrapedJudgingCriteria",
    "ScrapedPrize",
    "ScrapedSponsor",
    "ScrapedTimelineEvent",
    "discover_hackathons",
    "load_snapshot",
    "save_snapshot",
    "scrape_detail_page",
    "scrape_hackathon_tabs",
]
