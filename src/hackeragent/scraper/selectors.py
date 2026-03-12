"""Centralized CSS selectors for Devpost page parsing.

All selectors are defined in one place so when Devpost changes their UI,
only this file needs updating. Selectors are based on live page inspection
during Phase 2 research.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DevpostSelectors:
    """CSS selectors for extracting data from Devpost hackathon pages.

    These selectors target the current (2026-03) Devpost DOM structure.
    When Devpost changes their UI, update selectors here.
    """

    # Structured data
    JSON_LD_SCRIPT: str = 'script[type="application/ld+json"]'

    # Navigation and layout
    CHALLENGE_NAV: str = "#challenge-navigation"
    DATE_INFO: str = "[data-date-info-tag], #date-info-tag"

    # Prize section (on /details/sponsors page)
    PRIZE_SECTION: str = ".prize-list, .prizes-list, [class*='prize']"
    PRIZE_ITEM: str = ".prize, .prize-item, [class*='prize-']"
    PRIZE_NAME: str = ".prize-title, .prize-name, h6"
    PRIZE_AMOUNT: str = ".prize-amount, .value"

    # Sponsor section
    SPONSOR_LOGOS: str = "img[src*='challengepost/sponsors/logos'], .sponsors img"
    SPONSOR_SECTION: str = ".sponsors-section, [class*='sponsor']"
    SPONSOR_NAME: str = ".sponsor-name, img[alt]"

    # Judging criteria
    JUDGING_SECTION: str = ".judging-criteria, [class*='judging'], [class*='criteria']"
    JUDGING_ITEM: str = ".criterion, .judging-item"
    JUDGING_NAME: str = ".criterion-name, h5, h6"
    JUDGING_WEIGHT: str = ".criterion-weight, .weight, .percentage"

    # Content sections
    DESCRIPTION_SECTION: str = "#challenge-description, .challenge-description, [class*='description']"
    RULES_SECTION: str = "#challenge-rules, .challenge-rules, [class*='rules']"

    # Participants
    PARTICIPANTS_COUNT: str = ".participants-count, [class*='participant'] .count, nav a[href*='participants']"

    # Submission info
    SUBMISSION_COUNT: str = ".submission-count, [class*='submission'] .count, nav a[href*='submissions']"

    # Themes/tags
    THEMES: str = ".theme-tag, .tag, [class*='theme']"
