"""Integration tests for pipeline graph with PostgreSQL checkpointer and crash recovery.

These tests require a running PostgreSQL instance (via Docker Compose).
They test:
1. AsyncPostgresSaver checkpointer setup and table creation
2. Full pipeline invocation with checkpointing
3. Crash recovery: interrupted pipeline resumes from last checkpoint
"""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest
from langgraph.graph import END


# Test database URL for checkpointer (uses psycopg format, not asyncpg)
TEST_DB_URL_SYNC = os.environ.get(
    "HACKERAGENT_DATABASE_URL_SYNC",
    "postgresql+psycopg://postgres:postgres@localhost:5432/hackeragent",
)

# Checkpointer needs plain postgresql:// (psycopg default)
CHECKPOINTER_CONN_STRING = TEST_DB_URL_SYNC.replace(
    "postgresql+psycopg://", "postgresql://"
)


class TestGetCheckpointer:
    """Tests for get_checkpointer() context manager."""

    async def test_get_checkpointer_returns_saver(self):
        """get_checkpointer() should yield an AsyncPostgresSaver instance."""
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        from hackeragent.pipeline.checkpointer import get_checkpointer

        async with get_checkpointer() as checkpointer:
            assert isinstance(checkpointer, AsyncPostgresSaver)

    async def test_checkpointer_setup_creates_tables(self):
        """Calling setup() on the checkpointer should not raise errors."""
        from hackeragent.pipeline.checkpointer import get_checkpointer

        # Should not raise -- creates checkpoint tables if they don't exist
        async with get_checkpointer() as checkpointer:
            assert checkpointer is not None


class TestCompilePipeline:
    """Tests for compile_pipeline() context manager."""

    async def test_compile_pipeline_returns_compiled_graph(self):
        """compile_pipeline() should yield a compiled graph with checkpointer attached."""
        from hackeragent.pipeline.checkpointer import compile_pipeline

        async with compile_pipeline() as graph:
            assert graph is not None
            # Compiled graph should have an invoke method
            assert hasattr(graph, "ainvoke")


class TestPipelineWithCheckpointer:
    """Integration tests for pipeline invocation with PostgreSQL checkpointing."""

    async def test_pipeline_invocation_with_checkpointer(self):
        """Running pipeline with thread_id should persist checkpoints to PostgreSQL."""
        from hackeragent.pipeline.checkpointer import compile_pipeline

        async with compile_pipeline() as graph:
            config = {"configurable": {"thread_id": "test-hackathon-100"}}
            result = await graph.ainvoke(
                {
                    "hackathon_id": 100,
                    "current_stage": "discovered",
                    "error": None,
                    "retry_count": 0,
                },
                config=config,
            )

            # Pipeline should have moved through all stages
            assert result["current_stage"] == "submitting"
            assert result["error"] is None
            assert result["hackathon_id"] == 100

    async def test_pipeline_persists_state_across_invocations(self):
        """After pipeline completes, state should be retrievable via checkpointer."""
        from hackeragent.pipeline.checkpointer import compile_pipeline

        async with compile_pipeline() as graph:
            thread_id = "test-hackathon-persistence-200"
            config = {"configurable": {"thread_id": thread_id}}
            result = await graph.ainvoke(
                {
                    "hackathon_id": 200,
                    "current_stage": "discovered",
                    "error": None,
                    "retry_count": 0,
                },
                config=config,
            )

            # Get the state after completion -- should be the final state
            state = await graph.aget_state(config)
            assert state.values["current_stage"] == "submitting"
            assert state.values["hackathon_id"] == 200


class TestCrashRecovery:
    """Tests for crash recovery: interrupted pipeline resumes from last checkpoint."""

    async def test_crash_recovery_resumes_from_interrupted_node(self):
        """If a node raises an exception mid-way, re-invoking with the same
        thread_id should resume from the interrupted node, not from the beginning.

        Strategy: Patch build_node to raise on first call, succeed on second.
        The graph should checkpoint after ideate_node completes. When we re-invoke,
        it should resume at build (the node that failed), not at analyze.
        """
        import hackeragent.pipeline.graph as graph_module
        from hackeragent.pipeline.checkpointer import get_checkpointer
        from hackeragent.pipeline.graph import build_pipeline_graph
        from hackeragent.pipeline.nodes import (
            analyze_node,
            build_node,
            deploy_node,
            ideate_node,
            record_node,
            submit_node,
            test_node,
        )

        # Track which nodes were called
        call_log: list[str] = []
        build_call_count = 0

        async def tracked_analyze(state):
            call_log.append("analyze")
            return await analyze_node(state)

        async def tracked_ideate(state):
            call_log.append("ideate")
            return await ideate_node(state)

        async def crashing_build(state):
            nonlocal build_call_count
            build_call_count += 1
            call_log.append(f"build(attempt={build_call_count})")
            if build_call_count == 1:
                raise RuntimeError("Simulated crash during build")
            return await build_node(state)

        async def tracked_test(state):
            call_log.append("test_code")
            return await test_node(state)

        async def tracked_deploy(state):
            call_log.append("deploy")
            return await deploy_node(state)

        async def tracked_record(state):
            call_log.append("record")
            return await record_node(state)

        async def tracked_submit(state):
            call_log.append("submit")
            return await submit_node(state)

        thread_id = "test-crash-recovery-300"
        config = {"configurable": {"thread_id": thread_id}}

        # Patch node functions in the graph module (where build_pipeline_graph
        # captures references). Must patch BEFORE calling build_pipeline_graph().
        async with get_checkpointer() as checkpointer:
            # First invocation: should crash at build_node
            with patch.object(graph_module, "analyze_node", tracked_analyze), \
                 patch.object(graph_module, "ideate_node", tracked_ideate), \
                 patch.object(graph_module, "build_node", crashing_build), \
                 patch.object(graph_module, "test_node", tracked_test), \
                 patch.object(graph_module, "deploy_node", tracked_deploy), \
                 patch.object(graph_module, "record_node", tracked_record), \
                 patch.object(graph_module, "submit_node", tracked_submit):

                builder = build_pipeline_graph()
                graph = builder.compile(checkpointer=checkpointer)

                with pytest.raises(RuntimeError, match="Simulated crash"):
                    await graph.ainvoke(
                        {
                            "hackathon_id": 300,
                            "current_stage": "discovered",
                            "error": None,
                            "retry_count": 0,
                        },
                        config=config,
                    )

            # Verify first run: analyze and ideate completed, build crashed
            assert "analyze" in call_log
            assert "ideate" in call_log
            assert "build(attempt=1)" in call_log
            # test_code should NOT have been called (crash happened before)
            assert "test_code" not in call_log

            # Clear log for second invocation
            call_log.clear()

            # Second invocation: resume from build_node (same thread_id)
            with patch.object(graph_module, "analyze_node", tracked_analyze), \
                 patch.object(graph_module, "ideate_node", tracked_ideate), \
                 patch.object(graph_module, "build_node", crashing_build), \
                 patch.object(graph_module, "test_node", tracked_test), \
                 patch.object(graph_module, "deploy_node", tracked_deploy), \
                 patch.object(graph_module, "record_node", tracked_record), \
                 patch.object(graph_module, "submit_node", tracked_submit):

                builder = build_pipeline_graph()
                graph = builder.compile(checkpointer=checkpointer)

                result = await graph.ainvoke(None, config=config)

            # On resume, build_node should be re-executed (attempt 2) because
            # LangGraph re-runs the failed node. analyze and ideate should NOT
            # be re-executed since they were checkpointed.
            assert "analyze" not in call_log, (
                "analyze should NOT re-run on resume -- it was already checkpointed"
            )
            assert "ideate" not in call_log, (
                "ideate should NOT re-run on resume -- it was already checkpointed"
            )
            assert "build(attempt=2)" in call_log, (
                "build should re-run on resume (re-executes failed node)"
            )
            # The rest of the pipeline should complete
            assert "test_code" in call_log
            assert "deploy" in call_log
            assert "record" in call_log
            assert "submit" in call_log

            # Final state should be complete
            assert result["current_stage"] == "submitting"
            assert result["error"] is None
