"""Judging criteria extraction from hackathon pages.

Parses judging criteria sections extracting criterion name,
weight (percentage), and description. Handles both structured
and unstructured (prose) formats.
"""

from __future__ import annotations

import re

import structlog
from bs4 import BeautifulSoup, Tag

from hackeragent.scraper.models import ScrapedJudgingCriteria
from hackeragent.scraper.selectors import DevpostSelectors

logger = structlog.get_logger(__name__)
_selectors = DevpostSelectors()


def parse_judging_criteria(soup: BeautifulSoup) -> list[ScrapedJudgingCriteria]:
    """Extract judging criteria from a hackathon page.

    Looks for structured criteria (name, weight, description)
    first. Falls back to unstructured prose text if no structured
    criteria found.

    Args:
        soup: Parsed hackathon page HTML.

    Returns:
        List of ScrapedJudgingCriteria instances.
    """
    criteria: list[ScrapedJudgingCriteria] = []

    # Find the judging section
    judging_section = soup.select_one(_selectors.JUDGING_SECTION)
    if not judging_section:
        logger.debug("no_judging_section_found")
        return criteria

    # Try structured extraction first
    criterion_items = judging_section.select(_selectors.JUDGING_ITEM)

    if criterion_items:
        for item in criterion_items:
            try:
                criterion = _extract_structured_criterion(item)
                if criterion:
                    criteria.append(criterion)
            except Exception as exc:
                logger.warning(
                    "judging_criterion_extraction_failed",
                    error=str(exc),
                    html_snippet=str(item)[:200],
                )
    else:
        # Fallback: unstructured prose
        criterion = _extract_unstructured_criteria(judging_section)
        if criterion:
            criteria.append(criterion)

    logger.info("judging_criteria_extracted", count=len(criteria))
    return criteria


def _extract_structured_criterion(item: Tag) -> ScrapedJudgingCriteria | None:
    """Extract a single criterion from a structured item.

    Args:
        item: HTML element containing a single criterion.

    Returns:
        ScrapedJudgingCriteria or None if name cannot be extracted.
    """
    # Extract name
    name_elem = item.select_one(_selectors.JUDGING_NAME)
    name = name_elem.get_text(strip=True) if name_elem else None
    if not name:
        return None

    # Extract weight
    weight = None
    weight_elem = item.select_one(_selectors.JUDGING_WEIGHT)
    if weight_elem:
        weight = _parse_weight(weight_elem.get_text(strip=True))

    # Extract description - get text from p tags or remaining text
    description = None
    desc_elem = item.find("p")
    if desc_elem:
        description = desc_elem.get_text(strip=True)

    return ScrapedJudgingCriteria(
        name=name,
        weight=weight,
        description=description,
    )


def _extract_unstructured_criteria(section: Tag) -> ScrapedJudgingCriteria | None:
    """Extract criteria from unstructured prose text.

    When judging criteria are described in paragraph form rather
    than structured items, creates a single entry with the full text.

    Args:
        section: The judging criteria section element.

    Returns:
        Single ScrapedJudgingCriteria with name="unstructured", or None.
    """
    # Get all paragraph text from the section
    paragraphs = section.find_all("p")
    if not paragraphs:
        return None

    text = " ".join(p.get_text(strip=True) for p in paragraphs)
    if not text.strip():
        return None

    return ScrapedJudgingCriteria(
        name="unstructured",
        weight=None,
        description=text.strip(),
    )


def _parse_weight(text: str) -> float | None:
    """Parse a weight value from text like '40%' or '40'.

    Args:
        text: Raw weight text.

    Returns:
        Float weight (0-100) or None.
    """
    # Try pattern with percent sign
    match = re.search(r"(\d+(?:\.\d+)?)\s*%?", text.strip())
    if match:
        value = float(match.group(1))
        if 0 <= value <= 100:
            return value
    return None
