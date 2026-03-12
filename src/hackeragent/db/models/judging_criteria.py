"""JudgingCriteria ORM model for hackathon judging criteria."""

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hackeragent.db.base import Base


class JudgingCriteria(Base):
    """A judging criterion for a hackathon.

    Stores the criterion name, optional weight (percentage), and description.
    Weight is nullable because not all hackathons publish weighted criteria.
    """

    __tablename__ = "judging_criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationship
    hackathon: Mapped["Hackathon"] = relationship(  # noqa: F821
        back_populates="judging_criteria"
    )

    def __repr__(self) -> str:
        return (
            f"<JudgingCriteria(id={self.id}, name={self.name!r}, "
            f"weight={self.weight})>"
        )
