"""Scraper package for Devpost hackathon discovery.

Provides Pydantic validation models for scraped data and CSS selectors
for Devpost page parsing.
"""

from hackeragent.scraper.models import (
    ScrapedHackathon,
    ScrapedJudgingCriteria,
    ScrapedPrize,
    ScrapedSponsor,
    ScrapedTimelineEvent,
)
from hackeragent.scraper.selectors import DevpostSelectors

__all__ = [
    "DevpostSelectors",
    "ScrapedHackathon",
    "ScrapedJudgingCriteria",
    "ScrapedPrize",
    "ScrapedSponsor",
    "ScrapedTimelineEvent",
]
