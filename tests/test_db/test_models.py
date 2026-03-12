"""Tests for database models and pipeline state transitions.

Tests cover:
- PipelineState enum completeness (14 states)
- VALID_TRANSITIONS correctness (allowed and disallowed)
- Hackathon model creation with defaults
- Atomic state transitions with optimistic locking
- StateTransitionLog audit trail
- Settings configuration from environment
"""

import pytest
from sqlalchemy import select

from hackeragent.db.models.enums import PipelineState
from hackeragent.db.models.hackathon import Hackathon, StateTransitionLog
from hackeragent.pipeline.transitions import VALID_TRANSITIONS, transition_state


class TestPipelineStateEnum:
    """PipelineState enum has all 14 values."""

    def test_enum_has_14_values(self) -> None:
        assert len(PipelineState) == 14

    def test_enum_values(self) -> None:
        expected = {
            "discovered", "analyzing", "ideating", "building", "testing",
            "deploying", "recording", "submitting", "submitted", "judging",
            "won", "lost", "failed", "paused",
        }
        actual = {state.value for state in PipelineState}
        assert actual == expected

    def test_enum_is_str_subclass(self) -> None:
        """PipelineState inherits from str for easy serialization."""
        assert isinstance(PipelineState.DISCOVERED, str)
        assert PipelineState.DISCOVERED == "discovered"


class TestValidTransitions:
    """VALID_TRANSITIONS dict enforces correct pipeline flow."""

    def test_discovered_to_analyzing(self) -> None:
        assert PipelineState.ANALYZING in VALID_TRANSITIONS[PipelineState.DISCOVERED]

    def test_analyzing_to_ideating(self) -> None:
        assert PipelineState.IDEATING in VALID_TRANSITIONS[PipelineState.ANALYZING]

    def test_ideating_to_building(self) -> None:
        assert PipelineState.BUILDING in VALID_TRANSITIONS[PipelineState.IDEATING]

    def test_building_to_testing(self) -> None:
        assert PipelineState.TESTING in VALID_TRANSITIONS[PipelineState.BUILDING]

    def test_testing_to_deploying(self) -> None:
        assert PipelineState.DEPLOYING in VALID_TRANSITIONS[PipelineState.TESTING]

    def test_testing_can_loop_back_to_building(self) -> None:
        """Testing failures can send back to building for fixes."""
        assert PipelineState.BUILDING in VALID_TRANSITIONS[PipelineState.TESTING]

    def test_deploying_to_recording(self) -> None:
        assert PipelineState.RECORDING in VALID_TRANSITIONS[PipelineState.DEPLOYING]

    def test_recording_to_submitting(self) -> None:
        assert PipelineState.SUBMITTING in VALID_TRANSITIONS[PipelineState.RECORDING]

    def test_submitting_to_submitted(self) -> None:
        assert PipelineState.SUBMITTED in VALID_TRANSITIONS[PipelineState.SUBMITTING]

    def test_submitted_to_judging(self) -> None:
        assert PipelineState.JUDGING in VALID_TRANSITIONS[PipelineState.SUBMITTED]

    def test_judging_to_won_or_lost(self) -> None:
        assert PipelineState.WON in VALID_TRANSITIONS[PipelineState.JUDGING]
        assert PipelineState.LOST in VALID_TRANSITIONS[PipelineState.JUDGING]

    def test_failed_can_retry(self) -> None:
        """Failed hackathons can be retried from DISCOVERED."""
        assert PipelineState.DISCOVERED in VALID_TRANSITIONS[PipelineState.FAILED]

    def test_invalid_transition_discovered_to_submitted(self) -> None:
        """Cannot skip from DISCOVERED directly to SUBMITTED."""
        assert PipelineState.SUBMITTED not in VALID_TRANSITIONS[PipelineState.DISCOVERED]

    def test_won_is_terminal(self) -> None:
        """WON is a terminal state -- no outgoing transitions."""
        assert PipelineState.WON not in VALID_TRANSITIONS

    def test_lost_is_terminal(self) -> None:
        """LOST is a terminal state -- no outgoing transitions."""
        assert PipelineState.LOST not in VALID_TRANSITIONS

    def test_most_active_states_can_fail(self) -> None:
        """Active processing states should all allow transitioning to FAILED."""
        active_states = [
            PipelineState.DISCOVERED, PipelineState.ANALYZING,
            PipelineState.IDEATING, PipelineState.BUILDING,
            PipelineState.TESTING, PipelineState.DEPLOYING,
            PipelineState.RECORDING, PipelineState.SUBMITTING,
        ]
        for state in active_states:
            assert PipelineState.FAILED in VALID_TRANSITIONS[state], (
                f"{state} should allow transition to FAILED"
            )


class TestHackathonModel:
    """Hackathon model creation and defaults."""

    async def test_create_hackathon_with_required_fields(self, db_session) -> None:
        """A hackathon can be created with required fields."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/test-hack",
            name="Test Hackathon",
        )
        db_session.add(hackathon)
        await db_session.flush()

        assert hackathon.id is not None
        assert hackathon.devpost_url == "https://devpost.com/hackathons/test-hack"
        assert hackathon.name == "Test Hackathon"

    async def test_hackathon_defaults_to_discovered(self, db_session) -> None:
        """Hackathon status defaults to DISCOVERED when not specified."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/default-state",
            name="Default State Test",
        )
        db_session.add(hackathon)
        await db_session.flush()

        # Re-query to get the actual DB value
        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        fetched = result.scalar_one()
        assert fetched.status == PipelineState.DISCOVERED

    async def test_hackathon_has_timestamps(self, db_session) -> None:
        """Hackathon has created_at and updated_at timestamps."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/timestamps",
            name="Timestamp Test",
        )
        db_session.add(hackathon)
        await db_session.flush()

        result = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        fetched = result.scalar_one()
        assert fetched.created_at is not None
        assert fetched.updated_at is not None


class TestTransitionState:
    """Atomic state transitions with optimistic locking."""

    async def test_valid_transition_succeeds(self, db_session) -> None:
        """transition_state() succeeds for a valid transition."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/valid-transition",
            name="Valid Transition",
            status=PipelineState.DISCOVERED,
        )
        db_session.add(hackathon)
        await db_session.flush()

        result = await transition_state(
            db_session,
            hackathon.id,
            PipelineState.DISCOVERED,
            PipelineState.ANALYZING,
        )
        assert result is True

        # Verify the DB was updated
        fetched = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = fetched.scalar_one()
        assert h.status == PipelineState.ANALYZING

    async def test_optimistic_lock_fails_on_stale_state(self, db_session) -> None:
        """transition_state() returns False when current state doesn't match."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/stale-state",
            name="Stale State",
            status=PipelineState.ANALYZING,  # Actual state
        )
        db_session.add(hackathon)
        await db_session.flush()

        # Try to transition from DISCOVERED, but actual state is ANALYZING
        result = await transition_state(
            db_session,
            hackathon.id,
            PipelineState.DISCOVERED,  # Wrong from_state
            PipelineState.ANALYZING,
        )
        assert result is False

        # Verify the DB was NOT changed
        fetched = await db_session.execute(
            select(Hackathon).where(Hackathon.id == hackathon.id)
        )
        h = fetched.scalar_one()
        assert h.status == PipelineState.ANALYZING

    async def test_invalid_transition_raises_valueerror(self, db_session) -> None:
        """transition_state() raises ValueError for disallowed transitions."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/invalid-transition",
            name="Invalid Transition",
            status=PipelineState.DISCOVERED,
        )
        db_session.add(hackathon)
        await db_session.flush()

        with pytest.raises(ValueError, match="Invalid transition"):
            await transition_state(
                db_session,
                hackathon.id,
                PipelineState.DISCOVERED,
                PipelineState.SUBMITTED,  # Not a valid transition from DISCOVERED
            )

    async def test_transition_creates_audit_log(self, db_session) -> None:
        """Successful transition creates a StateTransitionLog entry."""
        hackathon = Hackathon(
            devpost_url="https://devpost.com/hackathons/audit-log",
            name="Audit Log Test",
            status=PipelineState.DISCOVERED,
        )
        db_session.add(hackathon)
        await db_session.flush()

        await transition_state(
            db_session,
            hackathon.id,
            PipelineState.DISCOVERED,
            PipelineState.ANALYZING,
        )

        # Check the audit log
        result = await db_session.execute(
            select(StateTransitionLog).where(
                StateTransitionLog.hackathon_id == hackathon.id
            )
        )
        logs = result.scalars().all()
        assert len(logs) == 1
        assert logs[0].from_state == PipelineState.DISCOVERED
        assert logs[0].to_state == PipelineState.ANALYZING
        assert logs[0].error_message is None


class TestSettings:
    """Settings configuration from environment variables."""

    def test_settings_loads_defaults(self) -> None:
        """Settings loads with default values."""
        from hackeragent.config import Settings

        # Create settings with no env file to test defaults
        s = Settings(_env_file=None)
        assert "postgresql+asyncpg://" in s.database_url
        assert "postgresql+psycopg://" in s.database_url_sync
        assert s.redis_url.startswith("redis://")
        assert s.llm_default_model == "anthropic/claude-sonnet-4-20250514"

    def test_settings_env_prefix(self) -> None:
        """Settings uses HACKERAGENT_ prefix for env vars."""
        import os

        from hackeragent.config import Settings

        os.environ["HACKERAGENT_DEBUG"] = "true"
        try:
            s = Settings(_env_file=None)
            assert s.debug is True
        finally:
            del os.environ["HACKERAGENT_DEBUG"]

    def test_settings_environment_default(self) -> None:
        """Settings defaults to development environment."""
        from hackeragent.config import Settings

        s = Settings(_env_file=None)
        assert s.environment == "development"
