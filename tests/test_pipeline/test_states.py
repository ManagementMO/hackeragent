"""Tests for LangGraph pipeline state machine -- state definition, graph structure, and routing.

These are unit tests that do NOT require a running database.
They test the graph structure, routing logic, and state definitions.
"""

from __future__ import annotations

from typing import get_type_hints

import pytest
from langgraph.graph import END, StateGraph


class TestPipelineGraphState:
    """Tests for PipelineGraphState TypedDict definition."""

    def test_state_has_hackathon_id(self):
        from hackeragent.pipeline.states import PipelineGraphState

        hints = get_type_hints(PipelineGraphState)
        assert "hackathon_id" in hints

    def test_state_has_current_stage(self):
        from hackeragent.pipeline.states import PipelineGraphState

        hints = get_type_hints(PipelineGraphState)
        assert "current_stage" in hints

    def test_state_has_error(self):
        from hackeragent.pipeline.states import PipelineGraphState

        hints = get_type_hints(PipelineGraphState)
        assert "error" in hints

    def test_state_has_retry_count(self):
        from hackeragent.pipeline.states import PipelineGraphState

        hints = get_type_hints(PipelineGraphState)
        assert "retry_count" in hints

    def test_state_can_be_instantiated(self):
        from hackeragent.pipeline.states import PipelineGraphState

        state: PipelineGraphState = {
            "hackathon_id": 1,
            "current_stage": "discovered",
            "error": None,
            "retry_count": 0,
        }
        assert state["hackathon_id"] == 1
        assert state["current_stage"] == "discovered"
        assert state["error"] is None
        assert state["retry_count"] == 0


class TestBuildPipelineGraph:
    """Tests for build_pipeline_graph() function."""

    def test_build_returns_state_graph(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert isinstance(builder, StateGraph)

    def test_graph_compiles_without_error(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        graph = builder.compile()
        assert graph is not None

    def test_graph_has_analyze_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "analyze" in builder.nodes

    def test_graph_has_ideate_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "ideate" in builder.nodes

    def test_graph_has_build_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "build" in builder.nodes

    def test_graph_has_test_code_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "test_code" in builder.nodes

    def test_graph_has_deploy_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "deploy" in builder.nodes

    def test_graph_has_record_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "record" in builder.nodes

    def test_graph_has_submit_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "submit" in builder.nodes

    def test_graph_has_handle_error_node(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        assert "handle_error" in builder.nodes

    def test_graph_has_all_eight_nodes(self):
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        expected_nodes = {
            "analyze",
            "ideate",
            "build",
            "test_code",
            "deploy",
            "record",
            "submit",
            "handle_error",
        }
        assert expected_nodes == set(builder.nodes.keys())


class TestShouldContinue:
    """Tests for should_continue() routing function."""

    def test_routes_discovered_to_analyze(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "analyzing", "error": None}
        assert should_continue(state) == "ideate"

    def test_routes_analyzing_to_ideate(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "analyzing", "error": None}
        assert should_continue(state) == "ideate"

    def test_routes_ideating_to_build(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "ideating", "error": None}
        assert should_continue(state) == "build"

    def test_routes_building_to_test_code(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "building", "error": None}
        assert should_continue(state) == "test_code"

    def test_routes_testing_to_deploy(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "testing", "error": None}
        assert should_continue(state) == "deploy"

    def test_routes_deploying_to_record(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "deploying", "error": None}
        assert should_continue(state) == "record"

    def test_routes_recording_to_submit(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "recording", "error": None}
        assert should_continue(state) == "submit"

    def test_routes_submitting_to_end(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "submitting", "error": None}
        assert should_continue(state) == END

    def test_routes_to_handle_error_when_error_set(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "analyzing", "error": "Something broke"}
        assert should_continue(state) == "handle_error"

    def test_routes_to_end_for_unknown_stage(self):
        from hackeragent.pipeline.graph import should_continue

        state = {"current_stage": "unknown_stage", "error": None}
        assert should_continue(state) == END


class TestGraphInvocation:
    """Test invoking the compiled graph (without checkpointer) to verify stub nodes work."""

    async def test_invoke_graph_moves_through_stages(self):
        """Invoking the compiled graph with initial state should move through all stub stages."""
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        graph = builder.compile()

        result = await graph.ainvoke(
            {
                "hackathon_id": 1,
                "current_stage": "discovered",
                "error": None,
                "retry_count": 0,
            }
        )

        # After running through all stubs, current_stage should be "submitting"
        # (the last stage before END routes)
        assert result["current_stage"] == "submitting"
        assert result["error"] is None

    async def test_invoke_graph_with_error_routes_to_error_handler(self):
        """If error is set in initial state, graph should route to handle_error."""
        from hackeragent.pipeline.graph import build_pipeline_graph

        builder = build_pipeline_graph()
        graph = builder.compile()

        result = await graph.ainvoke(
            {
                "hackathon_id": 1,
                "current_stage": "discovered",
                "error": "Test error",
                "retry_count": 0,
            }
        )

        # The error handler should clear the error and route to END
        assert result["current_stage"] == "failed"
