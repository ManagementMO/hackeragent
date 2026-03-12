"""Prize extraction from hackathon sponsor/prize pages.

Parses prize blocks from the sponsors/prizes page, extracting
name, amount text, numeric amount, sponsor association, and category.
"""

from __future__ import annotations

import re

import structlog
from bs4 import BeautifulSoup, Tag

from hackeragent.scraper.models import ScrapedPrize
from hackeragent.scraper.selectors import DevpostSelectors

logger = structlog.get_logger(__name__)
_selectors = DevpostSelectors()


def parse_prizes(soup: BeautifulSoup) -> list[ScrapedPrize]:
    """Extract prize records from a sponsors/prizes page.

    Iterates over prize sections and extracts structured data
    for each prize. Returns empty list if no prizes found.

    Args:
        soup: Parsed sponsors/prizes page HTML.

    Returns:
        List of ScrapedPrize instances.
    """
    prizes: list[ScrapedPrize] = []

    # Find the prize section container
    prize_section = soup.select_one(_selectors.PRIZE_SECTION)
    if not prize_section:
        logger.debug("no_prize_section_found")
        return prizes

    # Find individual prize items
    prize_items = prize_section.select(_selectors.PRIZE_ITEM)
    if not prize_items:
        # Fallback: try selecting directly from soup
        prize_items = soup.select(_selectors.PRIZE_ITEM)

    for item in prize_items:
        try:
            prize = _extract_single_prize(item)
            if prize:
                prizes.append(prize)
        except Exception as exc:
            logger.warning(
                "prize_extraction_failed",
                error=str(exc),
                html_snippet=str(item)[:200],
            )

    logger.info("prizes_extracted", count=len(prizes))
    return prizes


def _extract_single_prize(item: Tag) -> ScrapedPrize | None:
    """Extract a single prize from a prize item element.

    Args:
        item: A BeautifulSoup Tag for a single prize.

    Returns:
        ScrapedPrize or None if name cannot be extracted.
    """
    # Extract name
    name_elem = item.select_one(_selectors.PRIZE_NAME)
    name = name_elem.get_text(strip=True) if name_elem else None
    if not name:
        return None

    # Extract amount text
    amount_elem = item.select_one(_selectors.PRIZE_AMOUNT)
    amount = amount_elem.get_text(strip=True) if amount_elem else None

    # Parse numeric amount from dollar values
    amount_numeric = _parse_dollar_amount(amount) if amount else None

    # Infer category from context
    category = _infer_category(name, item)

    # Look for sponsor association
    sponsor_name = _find_sponsor_name(item)

    return ScrapedPrize(
        name=name,
        amount=amount,
        amount_numeric=amount_numeric,
        sponsor_name=sponsor_name,
        category=category,
    )


def _parse_dollar_amount(text: str) -> float | None:
    """Parse a dollar amount string to a float.

    Handles formats like "$5,000", "$10,000.00", "$500".
    Returns None for non-monetary amounts like "Echo Dot".

    Args:
        text: Raw amount text.

    Returns:
        Numeric amount or None.
    """
    match = re.match(r"\$\s*([\d,]+(?:\.\d{2})?)", text.strip())
    if match:
        return float(match.group(1).replace(",", ""))
    return None


def _infer_category(name: str, item: Tag) -> str | None:
    """Infer prize category from name and context.

    Returns "grand" for main prizes, "sponsor" for sponsor-specific,
    "track" for category-specific prizes.

    Args:
        name: Prize name.
        item: Prize HTML element for context.

    Returns:
        Category string or None.
    """
    name_lower = name.lower()

    if "grand" in name_lower or "first" in name_lower:
        return "grand"
    if "runner" in name_lower or "second" in name_lower or "third" in name_lower:
        return "grand"
    if "community" in name_lower or "choice" in name_lower:
        return "track"
    if "best" in name_lower:
        return "track"

    # Check if under a sponsor section
    parent = item.parent
    while parent:
        if parent.name in ("div", "section"):
            header = parent.find(["h3", "h4"], string=re.compile(r"sponsor", re.IGNORECASE))
            if header:
                return "sponsor"
        parent = parent.parent

    # Check if prize name contains a company name pattern
    if "challenge" in name_lower or "prize" in name_lower:
        # Names like "TechCorp Challenge Prize" suggest sponsor
        words = name.split()
        if len(words) >= 3:
            return "sponsor"

    return None


def _find_sponsor_name(item: Tag) -> str | None:
    """Try to find a sponsor name associated with this prize.

    Args:
        item: Prize HTML element.

    Returns:
        Sponsor name or None.
    """
    # Look for sponsor reference in parent hierarchy
    parent = item.parent
    while parent:
        if parent.name in ("div", "section"):
            sponsor_elem = parent.select_one(_selectors.SPONSOR_NAME)
            if sponsor_elem:
                text = sponsor_elem.get_text(strip=True)
                if text:
                    return text
        parent = parent.parent
    return None
