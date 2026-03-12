"""Scrape run statistical validation.

Detects anomalous scrape runs by comparing current stats against
historical averages. Used to catch API changes, widespread parse
failures, and scraper degradation.
"""

from __future__ import annotations

import structlog

logger = structlog.get_logger(__name__)


def validate_scrape_run(
    current_stats: dict, previous_runs: list[object]
) -> list[str]:
    """Validate a scrape run against historical statistics.

    Compares the current run's stats against the average of previous runs
    (up to last 5) to detect anomalies.

    Args:
        current_stats: Dict with keys: total_listed, total_scraped,
            total_errors, total_validation_flags.
        previous_runs: List of ScrapeRun objects (or any objects with
            total_listed, total_scraped, total_errors, total_validation_flags).

    Returns:
        List of warning strings. Empty list means all checks passed.
    """
    if not previous_runs:
        return []

    warnings: list[str] = []

    # Use last 5 runs for average calculation
    recent = previous_runs[-5:]

    # Check 1: total_listed significantly lower than historical average
    avg_listed = sum(r.total_listed for r in recent) / len(recent)
    current_listed = current_stats.get("total_listed", 0)
    if avg_listed > 0 and current_listed < avg_listed * 0.5:
        warnings.append(
            f"Low total_listed: {current_listed} is less than 50% of "
            f"historical average ({avg_listed:.0f}). Possible API change or outage."
        )

    # Check 2: high validation flags ratio
    current_scraped = current_stats.get("total_scraped", 0)
    current_flags = current_stats.get("total_validation_flags", 0)
    if current_scraped > 0 and current_flags > current_scraped * 0.5:
        ratio = current_flags / current_scraped * 100
        warnings.append(
            f"High quality issues: {current_flags} validation flags "
            f"({ratio:.0f}% of {current_scraped} scraped). "
            f"Widespread data quality problems detected."
        )

    # Check 3: high error rate
    current_errors = current_stats.get("total_errors", 0)
    if current_scraped > 0 and current_errors > current_scraped * 0.2:
        ratio = current_errors / current_scraped * 100
        warnings.append(
            f"High error rate: {current_errors} errors "
            f"({ratio:.0f}% of {current_scraped} scraped). "
            f"Scraping failures above threshold."
        )

    if warnings:
        logger.warning(
            "scrape_run_validation_warnings",
            warning_count=len(warnings),
            warnings=warnings,
        )
    else:
        logger.info("scrape_run_validation_passed")

    return warnings
