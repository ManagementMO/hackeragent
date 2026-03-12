"""Sponsor and HackathonSponsor ORM models.

Sponsors are global entities that can appear across multiple hackathons.
The HackathonSponsor join table tracks the relationship with context
(tier, required technology).
"""

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hackeragent.db.base import Base


class Sponsor(Base):
    """A sponsor that can appear across multiple hackathons.

    Sponsors have a unique name constraint to enable cross-hackathon
    sponsor mapping (INTL-03 requirement).
    """

    __tablename__ = "sponsors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(256), unique=True, nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Relationship to hackathons via join table
    hackathon_links: Mapped[list["HackathonSponsor"]] = relationship(
        back_populates="sponsor",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Sponsor(id={self.id}, name={self.name!r})>"


class HackathonSponsor(Base):
    """Association between a hackathon and a sponsor with context.

    Stores per-hackathon sponsor information like tier and required
    technology/APIs.
    """

    __tablename__ = "hackathon_sponsors"
    __table_args__ = (
        UniqueConstraint("hackathon_id", "sponsor_id", name="uq_hackathon_sponsor"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sponsor_id: Mapped[int] = mapped_column(
        ForeignKey("sponsors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    tier: Mapped[str | None] = mapped_column(String(64), nullable=True)
    required_tech: Mapped[list | None] = mapped_column(JSONB, nullable=True)

    # Relationships
    hackathon: Mapped["Hackathon"] = relationship(  # noqa: F821
        back_populates="hackathon_sponsors"
    )
    sponsor: Mapped["Sponsor"] = relationship(back_populates="hackathon_links")

    def __repr__(self) -> str:
        return (
            f"<HackathonSponsor(hackathon_id={self.hackathon_id}, "
            f"sponsor_id={self.sponsor_id}, tier={self.tier!r})>"
        )
