"""Prize ORM model for hackathon prize records."""

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hackeragent.db.base import Base


class Prize(Base):
    """Individual prize within a hackathon.

    Prizes are scraped from the hackathon's detail page and stored
    as separate records with a foreign key to the parent hackathon.
    """

    __tablename__ = "prizes"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    amount_text: Mapped[str | None] = mapped_column(String(256), nullable=True)
    amount_numeric: Mapped[float | None] = mapped_column(Float, nullable=True)
    sponsor_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationship
    hackathon: Mapped["Hackathon"] = relationship(back_populates="prizes")  # noqa: F821

    def __repr__(self) -> str:
        return f"<Prize(id={self.id}, name={self.name!r}, hackathon_id={self.hackathon_id})>"
