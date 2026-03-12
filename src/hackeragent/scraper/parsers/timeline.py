"""Timeline/date extraction from HTML and JSON-LD.

Extracts hackathon timeline events (registration, submission,
judging dates) from JSON-LD structured data and rendered HTML.
All dates are converted to UTC-aware datetimes.
"""

from __future__ import annotations

from datetime import UTC, datetime

import structlog
from bs4 import BeautifulSoup
from dateutil import parser as dateutil_parser

from hackeragent.scraper.models import ScrapedTimelineEvent
from hackeragent.scraper.selectors import DevpostSelectors

logger = structlog.get_logger(__name__)
_selectors = DevpostSelectors()


def extract_json_ld_dates(json_ld: dict | None) -> list[ScrapedTimelineEvent]:
    """Extract timeline events from JSON-LD structured data.

    Parses startDate and endDate from a JSON-LD Event object.
    Converts all dates to UTC.

    Args:
        json_ld: Parsed JSON-LD dict, or None.

    Returns:
        List of ScrapedTimelineEvent with UTC dates.
    """
    if json_ld is None:
        return []

    events: list[ScrapedTimelineEvent] = []

    date_field_map = {
        "startDate": "submission_start",
        "endDate": "submission_end",
    }

    for field, event_type in date_field_map.items():
        raw_date = json_ld.get(field)
        if not raw_date:
            continue

        try:
            dt = dateutil_parser.isoparse(raw_date)

            # Ensure timezone-aware
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            else:
                # Convert to UTC
                dt = dt.astimezone(UTC)

            events.append(
                ScrapedTimelineEvent(
                    event_type=event_type,
                    event_date=dt,
                    raw_text=raw_date,
                )
            )
        except (ValueError, TypeError) as exc:
            logger.warning(
                "json_ld_date_parse_failed",
                field=field,
                raw_date=raw_date,
                error=str(exc),
            )

    logger.debug("json_ld_dates_extracted", count=len(events))
    return events


def parse_timeline(
    soup: BeautifulSoup,
    json_ld: dict | None,
) -> list[ScrapedTimelineEvent]:
    """Extract all timeline events from a hackathon page.

    Combines JSON-LD dates with dates found in rendered HTML.
    Deduplicates events with the same type and date.

    Args:
        soup: Parsed hackathon page HTML.
        json_ld: Parsed JSON-LD dict (or None).

    Returns:
        List of ScrapedTimelineEvent, all with UTC dates.
    """
    events: list[ScrapedTimelineEvent] = []

    # Start with JSON-LD dates (most reliable)
    json_ld_events = extract_json_ld_dates(json_ld)
    events.extend(json_ld_events)

    # Extract dates from rendered HTML date sections
    html_events = _extract_html_dates(soup)
    events.extend(html_events)

    # Deduplicate by (event_type, date)
    seen: set[tuple[str, datetime]] = set()
    unique_events: list[ScrapedTimelineEvent] = []
    for event in events:
        key = (event.event_type, event.event_date)
        if key not in seen:
            seen.add(key)
            unique_events.append(event)

    logger.info(
        "timeline_events_extracted",
        json_ld_count=len(json_ld_events),
        html_count=len(html_events),
        unique_count=len(unique_events),
    )

    return unique_events


def _extract_html_dates(soup: BeautifulSoup) -> list[ScrapedTimelineEvent]:
    """Extract dates from rendered HTML date sections.

    Looks for date information in elements matching the DATE_INFO
    selector and attempts to parse date strings.

    Args:
        soup: Parsed HTML page.

    Returns:
        List of ScrapedTimelineEvent with UTC dates.
    """
    events: list[ScrapedTimelineEvent] = []

    date_elements = soup.select(_selectors.DATE_INFO)
    for elem in date_elements:
        for span in elem.find_all(["span", "div", "p"]):
            text = span.get_text(strip=True)
            if not text:
                continue

            event = _parse_date_text(text)
            if event:
                events.append(event)

    return events


def _parse_date_text(text: str) -> ScrapedTimelineEvent | None:
    """Parse a date string and infer the event type.

    Handles formats like:
    - "Registration closes: Mar 1, 2026 at 11:59pm EST"
    - "Submission deadline: Feb 28, 2026 at 11:59pm EST"

    Args:
        text: Raw date text.

    Returns:
        ScrapedTimelineEvent or None if parsing fails.
    """
    # Map keywords to event types
    keyword_map = {
        "registration opens": "registration_opens",
        "registration closes": "registration_closes",
        "submission deadline": "submission_end",
        "submission start": "submission_start",
        "submission end": "submission_end",
        "judging start": "judging_start",
        "judging end": "judging_end",
        "winners announced": "winners_announced",
    }

    text_lower = text.lower()
    event_type = None

    for keyword, etype in keyword_map.items():
        if keyword in text_lower:
            event_type = etype
            break

    if event_type is None:
        return None

    # Try to parse the date portion (after the colon)
    date_part = text
    if ":" in text:
        # Split on first colon to get the date portion
        parts = text.split(":", 1)
        if len(parts) == 2:
            date_part = parts[1].strip()

    try:
        dt = dateutil_parser.parse(date_part, fuzzy=True)

        # Ensure timezone-aware
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        else:
            dt = dt.astimezone(UTC)

        return ScrapedTimelineEvent(
            event_type=event_type,
            event_date=dt,
            raw_text=text,
        )
    except (ValueError, TypeError) as exc:
        logger.warning(
            "html_date_parse_failed",
            text=text,
            error=str(exc),
        )
        return None
