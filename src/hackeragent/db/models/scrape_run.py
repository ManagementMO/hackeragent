"""ScrapeRun ORM model for tracking scrape execution statistics."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from hackeragent.db.base import Base


class ScrapeRun(Base):
    """Tracks each scrape execution for monitoring and debugging.

    Stores statistics about the scrape run including counts of hackathons
    found, scraped, new, updated, and errors. Used by the health endpoint
    and Phase 10 monitoring dashboard.
    """

    __tablename__ = "scrape_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    total_listed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_scraped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_errors: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_validation_flags: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    canary_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    error_details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    trigger: Mapped[str] = mapped_column(String(32), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<ScrapeRun(id={self.id}, trigger={self.trigger!r}, "
            f"listed={self.total_listed}, scraped={self.total_scraped})>"
        )
