"""Pipeline state transition logic with optimistic locking.

Implements atomic state transitions with a valid transition map,
optimistic locking to prevent race conditions, and audit logging
to the StateTransitionLog table.
"""

from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from hackeragent.db.models.enums import PipelineState
from hackeragent.db.models.hackathon import Hackathon, StateTransitionLog

# Valid state transitions map.
# Each key maps to the list of states it can transition TO.
# Any transition not in this map is invalid and will raise ValueError.
VALID_TRANSITIONS: dict[PipelineState, list[PipelineState]] = {
    PipelineState.DISCOVERED: [PipelineState.ANALYZING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.ANALYZING: [PipelineState.IDEATING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.IDEATING: [PipelineState.BUILDING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.BUILDING: [PipelineState.TESTING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.TESTING: [PipelineState.DEPLOYING, PipelineState.BUILDING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.DEPLOYING: [PipelineState.RECORDING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.RECORDING: [PipelineState.SUBMITTING, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.SUBMITTING: [PipelineState.SUBMITTED, PipelineState.FAILED, PipelineState.PAUSED],
    PipelineState.SUBMITTED: [PipelineState.JUDGING],
    PipelineState.JUDGING: [PipelineState.WON, PipelineState.LOST],
    PipelineState.FAILED: [PipelineState.DISCOVERED],  # Retry from start
    PipelineState.PAUSED: [PipelineState.DISCOVERED],  # Resume from start
    # WON and LOST are terminal states -- no transitions out
}


async def transition_state(
    session: AsyncSession,
    hackathon_id: int,
    from_state: PipelineState,
    to_state: PipelineState,
    error_message: str | None = None,
) -> bool:
    """Atomically transition a hackathon's pipeline state.

    Uses optimistic locking: the UPDATE only succeeds if the current DB state
    matches `from_state`. This prevents race conditions where two processes
    try to advance the same hackathon simultaneously.

    Args:
        session: Async database session.
        hackathon_id: ID of the hackathon to transition.
        from_state: Expected current state (for optimistic lock).
        to_state: Desired new state.
        error_message: Optional error message (typically set when transitioning to FAILED).

    Returns:
        True if transition succeeded, False if current state didn't match
        (another process changed it first).

    Raises:
        ValueError: If the transition from_state -> to_state is not allowed.
    """
    # Validate the transition is allowed
    allowed = VALID_TRANSITIONS.get(from_state, [])
    if to_state not in allowed:
        raise ValueError(
            f"Invalid transition: {from_state.value} -> {to_state.value}. "
            f"Allowed transitions from {from_state.value}: "
            f"{[s.value for s in allowed]}"
        )

    # Atomic update with optimistic lock (WHERE status == from_state)
    result = await session.execute(
        update(Hackathon)
        .where(Hackathon.id == hackathon_id, Hackathon.status == from_state)
        .values(status=to_state, updated_at=datetime.now(UTC))
    )

    if result.rowcount != 1:
        # State changed since we read it -- optimistic lock failed
        return False

    # Log the transition for audit trail
    log_entry = StateTransitionLog(
        hackathon_id=hackathon_id,
        from_state=from_state,
        to_state=to_state,
        error_message=error_message,
    )
    session.add(log_entry)

    await session.commit()
    return True
