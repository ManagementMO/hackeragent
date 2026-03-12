"""Sponsor extraction from hackathon sponsor/prize pages.

Parses sponsor logos, names, tiers, and required technologies
from the sponsors section of hackathon pages.
"""

from __future__ import annotations

import re

import structlog
from bs4 import BeautifulSoup, Tag

from hackeragent.scraper.models import ScrapedSponsor
from hackeragent.scraper.selectors import DevpostSelectors

logger = structlog.get_logger(__name__)
_selectors = DevpostSelectors()


def parse_sponsors(soup: BeautifulSoup) -> list[ScrapedSponsor]:
    """Extract sponsor records from a sponsors/prizes page.

    Finds sponsor logos and extracts name, logo URL, tier,
    and any required technologies mentioned.

    Args:
        soup: Parsed sponsors/prizes page HTML.

    Returns:
        List of ScrapedSponsor instances.
    """
    sponsors: list[ScrapedSponsor] = []

    # Find sponsor section
    sponsor_section = soup.select_one(_selectors.SPONSOR_SECTION)
    if not sponsor_section:
        logger.debug("no_sponsor_section_found")
        return sponsors

    # Find sponsor logo images
    logo_imgs = sponsor_section.select(_selectors.SPONSOR_LOGOS)
    if not logo_imgs:
        # Fallback: find any images in sponsor section
        logo_imgs = sponsor_section.select("img")

    for img in logo_imgs:
        try:
            sponsor = _extract_sponsor_from_img(img, sponsor_section)
            if sponsor:
                sponsors.append(sponsor)
        except Exception as exc:
            logger.warning(
                "sponsor_extraction_failed",
                error=str(exc),
                html_snippet=str(img)[:200],
            )

    logger.info("sponsors_extracted", count=len(sponsors))
    return sponsors


def _extract_sponsor_from_img(img: Tag, section: Tag) -> ScrapedSponsor | None:
    """Extract sponsor data from an image element.

    Args:
        img: Image tag (sponsor logo).
        section: Parent sponsor section for context.

    Returns:
        ScrapedSponsor or None if name cannot be determined.
    """
    # Extract name from alt text or adjacent text
    name = img.get("alt", "").strip()
    if not name:
        # Try adjacent span/text
        name_elem = img.find_next_sibling("span")
        if name_elem:
            name = name_elem.get_text(strip=True)
    if not name:
        # Try parent's text content
        parent = img.parent
        if parent:
            name_elem = parent.select_one(_selectors.SPONSOR_NAME)
            if name_elem and name_elem != img:
                name = name_elem.get_text(strip=True)

    if not name:
        return None

    # Extract logo URL
    logo_url = img.get("src", "")

    # Determine tier from nearest section header
    tier = _find_tier(img)

    # Look for required technologies in nearby text
    required_tech = _find_required_tech(img)

    return ScrapedSponsor(
        name=name,
        logo_url=logo_url or None,
        tier=tier,
        required_tech=required_tech,
    )


def _find_tier(element: Tag) -> str | None:
    """Find the sponsor tier from the nearest section header.

    Looks upward through the DOM for headers containing tier keywords
    like "Gold", "Silver", "Platinum", etc.

    Args:
        element: Starting element to search from.

    Returns:
        Tier name or None.
    """
    tier_keywords = ["platinum", "gold", "silver", "bronze", "presenting", "title"]

    # Walk up the DOM looking for tier headers
    current = element.parent
    while current:
        if current.name in ("div", "section"):
            # Check preceding headers
            for header in current.find_all(["h2", "h3", "h4"], recursive=False):
                header_text = header.get_text(strip=True).lower()
                for keyword in tier_keywords:
                    if keyword in header_text:
                        # Return properly capitalized tier
                        return keyword.capitalize()

            # Also check headers that are siblings before this section
            prev_sibling = current.find_previous_sibling(["h2", "h3", "h4"])
            if prev_sibling:
                header_text = prev_sibling.get_text(strip=True).lower()
                for keyword in tier_keywords:
                    if keyword in header_text:
                        return keyword.capitalize()

        current = current.parent

    return None


def _find_required_tech(element: Tag) -> list[str]:
    """Find required technologies mentioned near a sponsor.

    Looks for descriptive text near the sponsor element that
    mentions APIs, SDKs, or specific tech requirements.

    Args:
        element: Sponsor element to search near.

    Returns:
        List of required technology names.
    """
    tech: list[str] = []

    # Look for nearby paragraph text
    parent = element.parent
    if parent:
        for p_tag in parent.find_all("p"):
            text = p_tag.get_text(strip=True)
            # Look for technology mentions
            api_match = re.findall(r"(\w+(?:\s+\w+)?\s+API\b)", text, re.IGNORECASE)
            sdk_match = re.findall(r"(\w+(?:\s+\w+)?\s+SDK\b)", text, re.IGNORECASE)
            tech.extend(api_match)
            tech.extend(sdk_match)

    return tech
