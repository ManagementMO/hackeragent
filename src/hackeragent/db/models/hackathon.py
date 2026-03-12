"""Hackathon ORM model and state transition audit log."""

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import Mapped, mapped_column, relationship

from hackeragent.db.base import Base
from hackeragent.db.models.enums import PipelineState


class Hackathon(Base):
    """A hackathon discovered on Devpost and tracked through the pipeline."""

    __tablename__ = "hackathons"

    id: Mapped[int] = mapped_column(primary_key=True)
    devpost_url: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[PipelineState] = mapped_column(
        ENUM(PipelineState, name="pipeline_state", create_type=True),
        default=PipelineState.DISCOVERED,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
    )

    # Relationship to transition logs
    transitions: Mapped[list["StateTransitionLog"]] = relationship(
        back_populates="hackathon",
        cascade="all, delete-orphan",
        order_by="StateTransitionLog.transitioned_at",
    )

    def __repr__(self) -> str:
        return f"<Hackathon(id={self.id}, name={self.name!r}, status={self.status})>"


class StateTransitionLog(Base):
    """Audit trail for pipeline state transitions. Enables crash recovery debugging."""

    __tablename__ = "state_transition_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_state: Mapped[PipelineState] = mapped_column(
        ENUM(PipelineState, name="pipeline_state", create_type=False),
        nullable=False,
    )
    to_state: Mapped[PipelineState] = mapped_column(
        ENUM(PipelineState, name="pipeline_state", create_type=False),
        nullable=False,
    )
    transitioned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationship back to hackathon
    hackathon: Mapped["Hackathon"] = relationship(back_populates="transitions")

    def __repr__(self) -> str:
        return (
            f"<StateTransitionLog(hackathon_id={self.hackathon_id}, "
            f"{self.from_state} -> {self.to_state})>"
        )
