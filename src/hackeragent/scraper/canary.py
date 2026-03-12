"""Canary hackathon verification for scrape correctness.

Defines a set of well-known hackathons with expected data. After each
scrape run, canary hackathons are checked to verify that the scraper
is still extracting data correctly. Catches parser regressions and
Devpost HTML structure changes.
"""

from __future__ import annotations

import structlog

from hackeragent.scraper.models import ScrapedHackathon

logger = structlog.get_logger(__name__)

# Well-known hackathons with stable structural expectations.
# These check that the scraper can correctly extract titles and detect prizes --
# not exact content values (which change over time).
CANARY_HACKATHONS: list[dict] = [
    {
        "devpost_url": "https://hackmit.devpost.com",
        "expected_title": "HackMIT",
        "expected_has_prizes": True,
        "expected_min_prizes": 1,
    },
    {
        "devpost_url": "https://calhacks-11.devpost.com",
        "expected_title": "Cal Hacks 11.0",
        "expected_has_prizes": True,
        "expected_min_prizes": 1,
    },
    {
        "devpost_url": "https://treehacks-2025.devpost.com",
        "expected_title": "TreeHacks 2025",
        "expected_has_prizes": True,
        "expected_min_prizes": 1,
    },
]


def verify_canaries(
    scraped_data: dict[str, ScrapedHackathon],
    canary_defs: list[dict] | None = None,
) -> tuple[bool, list[str]]:
    """Verify known hackathons against expected values.

    Checks structural extraction correctness: title matches, prizes exist
    when expected, etc. Does not check exact content values since those
    change over time.

    Args:
        scraped_data: Dict mapping devpost_url -> ScrapedHackathon for
            all hackathons scraped in the current run.
        canary_defs: Optional custom canary definitions. Uses
            CANARY_HACKATHONS if not provided.

    Returns:
        Tuple of (all_passed, list of failure messages).
        If all_passed is True, messages list is empty.
    """
    canaries = canary_defs if canary_defs is not None else CANARY_HACKATHONS
    messages: list[str] = []

    for canary in canaries:
        url = canary["devpost_url"]
        expected_title = canary["expected_title"]

        # Check if canary hackathon was found in scraped data
        if url not in scraped_data:
            messages.append(
                f"Canary not found in scraped data: {url} "
                f"(expected: {expected_title})"
            )
            continue

        scraped = scraped_data[url]

        # Check title match
        if scraped.title != expected_title:
            messages.append(
                f"Canary title mismatch for {url}: "
                f"expected '{expected_title}', got '{scraped.title}'"
            )

        # Check prizes if expected
        if canary.get("expected_has_prizes"):
            min_prizes = canary.get("expected_min_prizes", 1)
            if len(scraped.prizes) < min_prizes:
                messages.append(
                    f"Canary prize check failed for {url}: "
                    f"expected at least {min_prizes} prizes, "
                    f"got {len(scraped.prizes)}"
                )

    all_passed = len(messages) == 0

    if all_passed:
        logger.info("canary_verification_passed", canary_count=len(canaries))
    else:
        logger.warning(
            "canary_verification_failed",
            canary_count=len(canaries),
            failure_count=len(messages),
            failures=messages,
        )

    return all_passed, messages
