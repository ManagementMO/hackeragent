"""Pydantic validation models for scraped Devpost hackathon data.

These models define the contract between the scraper and the rest of the system.
All scraped data is validated through these models before database persistence.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator

from hackeragent.db.models.enums import DataQualityFlag


class ScrapedPrize(BaseModel):
    """Validated prize data extracted from a hackathon page."""

    name: str
    amount: str | None = None
    amount_numeric: float | None = None
    sponsor_name: str | None = None
    category: Literal["grand", "sponsor", "track"] | None = None


class ScrapedSponsor(BaseModel):
    """Validated sponsor data extracted from a hackathon page."""

    name: str
    logo_url: str | None = None
    tier: str | None = None
    required_tech: list[str] = Field(default_factory=list)


class ScrapedTimelineEvent(BaseModel):
    """Validated timeline event with mandatory timezone-aware datetime."""

    event_type: str
    event_date: datetime
    raw_text: str | None = None

    @field_validator("event_date")
    @classmethod
    def must_be_timezone_aware(cls, v: datetime) -> datetime:
        """Reject naive datetimes -- all dates must have timezone info."""
        if v.tzinfo is None:
            raise ValueError("event_date must be timezone-aware (has tzinfo)")
        return v


class ScrapedJudgingCriteria(BaseModel):
    """Validated judging criterion extracted from a hackathon page."""

    name: str
    weight: float | None = Field(default=None, ge=0.0, le=100.0)
    description: str | None = None


class ScrapedHackathon(BaseModel):
    """Validated hackathon data from scraping.

    Required fields: devpost_url and title.
    All other fields are optional to support partial data ingestion.
    """

    # Required
    devpost_url: HttpUrl
    title: str

    # From API listing
    open_state: str | None = None
    thumbnail_url: str | None = None
    prize_amount_display: str | None = None
    registrations_count: int | None = None
    submission_count: int | None = None
    themes: list[str] = Field(default_factory=list)

    @field_validator("themes", mode="before")
    @classmethod
    def coerce_theme_dicts_to_strings(cls, v: list) -> list[str]:
        """Normalize themes input: Devpost API returns dicts like {"id": 6, "name": "ML/AI"}.

        - str items pass through unchanged
        - dict items with "name" key extract the name
        - dict items without "name" fall back to str(item)
        """
        result: list[str] = []
        for item in v:
            if isinstance(item, str):
                result.append(item)
            elif isinstance(item, dict):
                result.append(item.get("name") or str(item))
            else:
                result.append(str(item))
        return result
    organization_name: str | None = None
    submission_period_dates: str | None = None

    # From detail page
    description_html: str | None = None
    rules_html: str | None = None

    # Nested collections
    prizes: list[ScrapedPrize] = Field(default_factory=list)
    sponsors: list[ScrapedSponsor] = Field(default_factory=list)
    timeline_events: list[ScrapedTimelineEvent] = Field(default_factory=list)
    judging_criteria: list[ScrapedJudgingCriteria] = Field(default_factory=list)

    # Snapshot
    snapshot_path: str | None = None

    def compute_quality_flags(self) -> int:
        """Compute a DataQualityFlag bitmask based on which sections are missing.

        Returns 0 (COMPLETE) if all optional sections have data.
        """
        flags = DataQualityFlag.COMPLETE
        if not self.prizes:
            flags |= DataQualityFlag.MISSING_PRIZES
        if not self.sponsors:
            flags |= DataQualityFlag.MISSING_SPONSORS
        if not self.timeline_events:
            flags |= DataQualityFlag.MISSING_TIMELINE
        if not self.judging_criteria:
            flags |= DataQualityFlag.MISSING_JUDGING
        if not self.rules_html:
            flags |= DataQualityFlag.MISSING_RULES
        if not self.description_html:
            flags |= DataQualityFlag.MISSING_DESCRIPTION
        return int(flags)
