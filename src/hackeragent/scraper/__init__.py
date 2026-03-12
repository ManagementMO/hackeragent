"""Scraper package for Devpost hackathon discovery.

Provides Pydantic validation models for scraped data, CSS selectors
for Devpost page parsing, API client, browser management, scrapers,
snapshot storage, deduplication, validation, canary verification,
scrape orchestration, and scheduling.
"""

from hackeragent.scraper.browser import BrowserManager
from hackeragent.scraper.canary import CANARY_HACKATHONS, verify_canaries
from hackeragent.scraper.deadline import get_submission_deadline, has_sufficient_lead_time
from hackeragent.scraper.client import DevpostAPIClient
from hackeragent.scraper.dedup import upsert_hackathon, upsert_related_records
from hackeragent.scraper.detail_scraper import scrape_detail_page, scrape_hackathon_tabs
from hackeragent.scraper.listing_scraper import discover_hackathons
from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)
from hackeragent.scraper.orchestrator import run_scrape
from hackeragent.scraper.scheduler import setup_scheduler
from hackeragent.scraper.selectors import DevpostSelectors
from hackeragent.scraper.snapshots import load_snapshot, save_snapshot
from hackeragent.scraper.validator import validate_scrape_run

__all__ = [
    "BrowserManager",
    "CANARY_HACKATHONS",
    "DevpostAPIClient",
    "DevpostSelectors",
    "ScrapedHackathon",
    "ScrapedJudgingCriteria",
    "ScrapedPrize",
    "ScrapedSponsor",
    "ScrapedTimelineEvent",
    "discover_hackathons",
    "get_submission_deadline",
    "has_sufficient_lead_time",
    "load_snapshot",
    "run_scrape",
    "save_snapshot",
    "scrape_detail_page",
    "scrape_hackathon_tabs",
    "setup_scheduler",
    "upsert_hackathon",
    "upsert_related_records",
    "validate_scrape_run",
    "verify_canaries",
]
