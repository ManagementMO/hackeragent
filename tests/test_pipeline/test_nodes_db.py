"""Tests verifying pipeline nodes persist state transitions to the database.

Each node should call transition_state() with the correct (from_state, to_state)
pair to keep the Hackathon.status column in sync with pipeline progress.

These tests mock async_session_factory and transition_state to verify correct
wiring without requiring a real database connection.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from hackeragent.db.models.enums import PipelineState
from hackeragent.pipeline.states import PipelineGraphState


def _make_state(
    hackathon_id: int = 1,
    current_stage: str = "discovered",
    error: str | None = None,
    retry_count: int = 0,
) -> PipelineGraphState:
    """Helper to create a PipelineGraphState dict for testing."""
    return {
        "hackathon_id": hackathon_id,
        "current_stage": current_stage,
        "error": error,
        "retry_count": retry_count,
    }


def _mock_session_factory():
    """Create a mock async_session_factory that returns an async context manager."""
    mock_session = AsyncMock()
    mock_factory = MagicMock()
    # async_session_factory() returns an async context manager
    mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
    mock_factory.return_value.__aexit__ = AsyncMock(return_value=False)
    return mock_factory, mock_session


class TestAnalyzeNodeDB:
    """Test analyze_node calls transition_state with correct states."""

    async def test_calls_transition_state_discovered_to_analyzing(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import analyze_node

            state = _make_state(hackathon_id=42)
            result = await analyze_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.DISCOVERED, PipelineState.ANALYZING, None
        )
        assert result["current_stage"] == "analyzing"


class TestIdeateNodeDB:
    """Test ideate_node calls transition_state with correct states."""

    async def test_calls_transition_state_analyzing_to_ideating(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import ideate_node

            state = _make_state(hackathon_id=42, current_stage="analyzing")
            result = await ideate_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.ANALYZING, PipelineState.IDEATING, None
        )
        assert result["current_stage"] == "ideating"


class TestBuildNodeDB:
    """Test build_node calls transition_state with correct states."""

    async def test_calls_transition_state_ideating_to_building(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import build_node

            state = _make_state(hackathon_id=42, current_stage="ideating")
            result = await build_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.IDEATING, PipelineState.BUILDING, None
        )
        assert result["current_stage"] == "building"


class TestTestNodeDB:
    """Test test_node calls transition_state with correct states."""

    async def test_calls_transition_state_building_to_testing(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import test_node

            state = _make_state(hackathon_id=42, current_stage="building")
            result = await test_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.BUILDING, PipelineState.TESTING, None
        )
        assert result["current_stage"] == "testing"


class TestDeployNodeDB:
    """Test deploy_node calls transition_state with correct states."""

    async def test_calls_transition_state_testing_to_deploying(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import deploy_node

            state = _make_state(hackathon_id=42, current_stage="testing")
            result = await deploy_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.TESTING, PipelineState.DEPLOYING, None
        )
        assert result["current_stage"] == "deploying"


class TestRecordNodeDB:
    """Test record_node calls transition_state with correct states."""

    async def test_calls_transition_state_deploying_to_recording(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import record_node

            state = _make_state(hackathon_id=42, current_stage="deploying")
            result = await record_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.DEPLOYING, PipelineState.RECORDING, None
        )
        assert result["current_stage"] == "recording"


class TestSubmitNodeDB:
    """Test submit_node calls transition_state with correct states."""

    async def test_calls_transition_state_recording_to_submitting(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import submit_node

            state = _make_state(hackathon_id=42, current_stage="recording")
            result = await submit_node(state)

        mock_transition.assert_called_once_with(
            mock_session, 42, PipelineState.RECORDING, PipelineState.SUBMITTING, None
        )
        assert result["current_stage"] == "submitting"


class TestErrorHandlerNodeDB:
    """Test error_handler_node calls transition_state with FAILED state."""

    async def test_calls_transition_state_to_failed(self):
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=True)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import error_handler_node

            state = _make_state(
                hackathon_id=42,
                current_stage="building",
                error="Something broke",
            )
            result = await error_handler_node(state)

        mock_transition.assert_called_once_with(
            mock_session,
            42,
            PipelineState.BUILDING,
            PipelineState.FAILED,
            "Something broke",
        )
        assert result["current_stage"] == "failed"


class TestOptimisticLockFailure:
    """Test that nodes handle transition_state returning False gracefully."""

    async def test_node_continues_when_transition_returns_false(self):
        """If transition_state returns False (lock failure), the node should
        log a warning but NOT raise -- idempotency pattern."""
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(return_value=False)

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import analyze_node

            state = _make_state(hackathon_id=42)
            # Should NOT raise
            result = await analyze_node(state)

        assert result["current_stage"] == "analyzing"
        mock_transition.assert_called_once()


class TestDBFailureGraceful:
    """Test that nodes handle DB errors gracefully without crashing."""

    async def test_node_continues_when_db_raises_exception(self):
        """If the DB session or transition_state raises an exception,
        the node should log a warning and continue without crashing."""
        mock_factory, mock_session = _mock_session_factory()
        mock_transition = AsyncMock(side_effect=Exception("DB connection lost"))

        with patch("hackeragent.pipeline.nodes.async_session_factory", mock_factory), \
             patch("hackeragent.pipeline.nodes.transition_state", mock_transition):
            from hackeragent.pipeline.nodes import analyze_node

            state = _make_state(hackathon_id=42)
            # Should NOT raise even though transition_state blew up
            result = await analyze_node(state)

        assert result["current_stage"] == "analyzing"
