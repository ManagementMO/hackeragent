"""Stub node functions for each pipeline stage.

Each node receives the PipelineGraphState dict, updates current_stage to
reflect the work done, and returns the updated state. In Phase 1 these are
stubs -- later phases will implement real agent logic.

Nodes are designed for idempotency: they check if the transition was already
made before attempting it (transition_state returns False if the current DB
state doesn't match, meaning the transition was already applied).
"""

from __future__ import annotations

import structlog

from hackeragent.db.engine import async_session_factory
from hackeragent.db.models.enums import PipelineState
from hackeragent.pipeline.states import PipelineGraphState
from hackeragent.pipeline.transitions import transition_state

logger = structlog.get_logger(__name__)

# Maps node name to (expected_from_state, target_to_state) for DB persistence
NODE_STATE_MAP: dict[str, tuple[PipelineState, PipelineState]] = {
    "analyze": (PipelineState.DISCOVERED, PipelineState.ANALYZING),
    "ideate": (PipelineState.ANALYZING, PipelineState.IDEATING),
    "build": (PipelineState.IDEATING, PipelineState.BUILDING),
    "test_code": (PipelineState.BUILDING, PipelineState.TESTING),
    "deploy": (PipelineState.TESTING, PipelineState.DEPLOYING),
    "record": (PipelineState.DEPLOYING, PipelineState.RECORDING),
    "submit": (PipelineState.RECORDING, PipelineState.SUBMITTING),
}


async def _persist_transition(
    hackathon_id: int,
    from_state: PipelineState,
    to_state: PipelineState,
    error_message: str | None = None,
) -> None:
    """Persist a pipeline state transition to the database.

    Handles the case where the hackathon doesn't exist in the DB
    (e.g., test/dry-run mode) or the transition was already applied
    (idempotency). Logs warnings but never raises.
    """
    try:
        async with async_session_factory() as session:
            success = await transition_state(
                session, hackathon_id, from_state, to_state, error_message
            )
            if not success:
                logger.warning(
                    "transition_already_applied_or_lock_failed",
                    hackathon_id=hackathon_id,
                    from_state=from_state.value,
                    to_state=to_state.value,
                )
    except Exception as exc:
        logger.warning(
            "db_transition_failed",
            hackathon_id=hackathon_id,
            from_state=from_state.value,
            to_state=to_state.value,
            error=str(exc),
        )


async def analyze_node(state: PipelineGraphState) -> PipelineGraphState:
    """Analyze hackathon requirements and constraints.

    TODO: Implement real analysis logic in Phase 3.
    - Scrape hackathon page for rules, themes, prizes
    - Extract submission requirements
    - Identify technology constraints
    """
    logger.info("analyze_node", hackathon_id=state["hackathon_id"], stage="analyzing")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.DISCOVERED,
        PipelineState.ANALYZING,
    )
    return {**state, "current_stage": "analyzing"}


async def ideate_node(state: PipelineGraphState) -> PipelineGraphState:
    """Generate project ideas based on hackathon analysis.

    TODO: Implement real ideation logic in Phase 4.
    - Use LLM to brainstorm project ideas
    - Evaluate ideas against hackathon criteria
    - Select the best idea
    """
    logger.info("ideate_node", hackathon_id=state["hackathon_id"], stage="ideating")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.ANALYZING,
        PipelineState.IDEATING,
    )
    return {**state, "current_stage": "ideating"}


async def build_node(state: PipelineGraphState) -> PipelineGraphState:
    """Build the hackathon project.

    TODO: Implement real build logic in Phase 5.
    - Generate project code using LLM
    - Create required files and structure
    - Implement core functionality
    """
    logger.info("build_node", hackathon_id=state["hackathon_id"], stage="building")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.IDEATING,
        PipelineState.BUILDING,
    )
    return {**state, "current_stage": "building"}


async def test_node(state: PipelineGraphState) -> PipelineGraphState:
    """Test the built project.

    TODO: Implement real testing logic in Phase 6.
    - Run generated tests
    - Validate functionality
    - Check for errors and fix issues
    """
    logger.info("test_node", hackathon_id=state["hackathon_id"], stage="testing")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.BUILDING,
        PipelineState.TESTING,
    )
    return {**state, "current_stage": "testing"}


async def deploy_node(state: PipelineGraphState) -> PipelineGraphState:
    """Deploy the project for demo purposes.

    TODO: Implement real deployment logic in Phase 6.
    - Deploy to hosting platform
    - Verify deployment is accessible
    - Get live URL
    """
    logger.info("deploy_node", hackathon_id=state["hackathon_id"], stage="deploying")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.TESTING,
        PipelineState.DEPLOYING,
    )
    return {**state, "current_stage": "deploying"}


async def record_node(state: PipelineGraphState) -> PipelineGraphState:
    """Record a demo video of the project.

    TODO: Implement real recording logic in Phase 7.
    - Generate demo script
    - Record video or create animated walkthrough
    - Process and upload video
    """
    logger.info("record_node", hackathon_id=state["hackathon_id"], stage="recording")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.DEPLOYING,
        PipelineState.RECORDING,
    )
    return {**state, "current_stage": "recording"}


async def submit_node(state: PipelineGraphState) -> PipelineGraphState:
    """Submit the project to the hackathon.

    TODO: Implement real submission logic in Phase 8.
    - Fill in submission form
    - Upload required files
    - Verify submission was accepted
    """
    logger.info("submit_node", hackathon_id=state["hackathon_id"], stage="submitting")
    await _persist_transition(
        state["hackathon_id"],
        PipelineState.RECORDING,
        PipelineState.SUBMITTING,
    )
    return {**state, "current_stage": "submitting"}


async def error_handler_node(state: PipelineGraphState) -> PipelineGraphState:
    """Handle pipeline errors.

    TODO: Implement real error recovery logic in later phases.
    - Log the error details
    - Determine if retryable
    - Either retry or mark as permanently failed
    """
    logger.error(
        "error_handler_node",
        hackathon_id=state["hackathon_id"],
        error=state.get("error"),
        retry_count=state.get("retry_count", 0),
    )
    # Map current_stage string to PipelineState for the from_state
    try:
        current = PipelineState(state["current_stage"])
    except ValueError:
        current = None
    if current:
        await _persist_transition(
            state["hackathon_id"],
            current,
            PipelineState.FAILED,
            error_message=state.get("error"),
        )
    return {
        **state,
        "current_stage": "failed",
        "error": None,  # Clear error after handling
        "retry_count": state.get("retry_count", 0) + 1,
    }
