"""TimelineEvent ORM model for hackathon date tracking."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hackeragent.db.base import Base


class TimelineEvent(Base):
    """A timeline event associated with a hackathon.

    Stores registration opens/closes, submission start/end, judging period,
    winner announcement dates. All dates are timezone-aware UTC.
    """

    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    event_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    raw_text: Mapped[str | None] = mapped_column(String(256), nullable=True)

    # Relationship
    hackathon: Mapped["Hackathon"] = relationship(  # noqa: F821
        back_populates="timeline_events"
    )

    def __repr__(self) -> str:
        return (
            f"<TimelineEvent(id={self.id}, type={self.event_type!r}, "
            f"date={self.event_date})>"
        )
