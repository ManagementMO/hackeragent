"""General metadata extraction (description, rules, themes, counts).

Extracts non-prize/sponsor metadata from hackathon pages including
JSON-LD structured data, description HTML, rules HTML, theme tags,
and participant/submission counts.
"""

from __future__ import annotations

import json
import re

import structlog
from bs4 import BeautifulSoup

from hackeragent.scraper.selectors import DevpostSelectors

logger = structlog.get_logger(__name__)
_selectors = DevpostSelectors()


def extract_json_ld(soup: BeautifulSoup) -> dict | None:
    """Extract and parse JSON-LD structured data from a page.

    Finds the first <script type="application/ld+json"> tag and
    parses its content as JSON.

    Args:
        soup: Parsed HTML page.

    Returns:
        Parsed JSON-LD dict, or None if not found or invalid.
    """
    try:
        script = soup.select_one(_selectors.JSON_LD_SCRIPT)
        if script and script.string:
            return json.loads(script.string)
    except (json.JSONDecodeError, Exception) as exc:
        logger.warning("json_ld_parse_failed", error=str(exc))
    return None


def parse_metadata(
    overview_soup: BeautifulSoup,
    rules_soup: BeautifulSoup | None = None,
) -> dict:
    """Extract general metadata from overview and rules pages.

    Args:
        overview_soup: Parsed overview page HTML.
        rules_soup: Parsed rules page HTML (optional).

    Returns:
        Dict with keys: description_html, rules_html, themes,
        registrations_count, submission_count.
    """
    result: dict = {
        "description_html": None,
        "rules_html": None,
        "themes": [],
        "registrations_count": None,
        "submission_count": None,
    }

    # Extract description HTML
    try:
        desc_section = overview_soup.select_one(_selectors.DESCRIPTION_SECTION)
        if desc_section:
            result["description_html"] = str(desc_section)
    except Exception as exc:
        logger.warning("description_parse_failed", error=str(exc))

    # Extract rules HTML
    if rules_soup is not None:
        try:
            rules_section = rules_soup.select_one(_selectors.RULES_SECTION)
            if rules_section:
                result["rules_html"] = str(rules_section)
        except Exception as exc:
            logger.warning("rules_parse_failed", error=str(exc))

    # Extract themes
    try:
        theme_tags = overview_soup.select(_selectors.THEMES)
        result["themes"] = [tag.get_text(strip=True) for tag in theme_tags if tag.get_text(strip=True)]
    except Exception as exc:
        logger.warning("themes_parse_failed", error=str(exc))

    # Extract participant count from nav links
    try:
        count = _extract_count_from_link(overview_soup, "participants")
        if count is not None:
            result["registrations_count"] = count
    except Exception as exc:
        logger.warning("participants_count_parse_failed", error=str(exc))

    # Extract submission count from nav links
    try:
        count = _extract_count_from_link(overview_soup, "submissions")
        if count is not None:
            result["submission_count"] = count
    except Exception as exc:
        logger.warning("submission_count_parse_failed", error=str(exc))

    return result


def _extract_count_from_link(soup: BeautifulSoup, keyword: str) -> int | None:
    """Extract a count from a navigation link text like 'Participants (523)'.

    Args:
        soup: Parsed HTML page.
        keyword: Keyword to search for in link text (e.g., "participants").

    Returns:
        Extracted integer count, or None if not found.
    """
    # Look for links containing the keyword
    for link in soup.find_all("a"):
        text = link.get_text(strip=True)
        if keyword.lower() in text.lower():
            match = re.search(r"\((\d[\d,]*)\)", text)
            if match:
                return int(match.group(1).replace(",", ""))
    return None
