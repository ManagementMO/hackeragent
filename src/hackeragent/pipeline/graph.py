"""LangGraph StateGraph definition for the hackathon pipeline.

Defines the full pipeline graph with all stage nodes and conditional edges.
The graph is returned as a builder (not compiled) -- compilation happens
with the checkpointer in checkpointer.py.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from hackeragent.pipeline.nodes import (
    analyze_node,
    build_node,
    deploy_node,
    error_handler_node,
    ideate_node,
    record_node,
    submit_node,
    test_node,
)
from hackeragent.pipeline.states import PipelineGraphState

# Stage routing map: current_stage value -> next node name.
# After each node updates current_stage, should_continue() uses this
# to route to the next node in the pipeline sequence.
STAGE_SEQUENCE: dict[str, str] = {
    "discovered": "analyze",
    "analyzing": "ideate",
    "ideating": "build",
    "building": "test_code",
    "testing": "deploy",
    "deploying": "record",
    "recording": "submit",
    "submitting": END,
}


def should_continue(state: PipelineGraphState) -> str:
    """Route to the next stage or handle error.

    This is the conditional edge function used after every stage node.
    It reads the current_stage from state and routes to the appropriate
    next node. If an error is set, it always routes to handle_error.

    Args:
        state: Current pipeline graph state.

    Returns:
        Name of the next node to execute, or END to terminate.
    """
    if state.get("error"):
        return "handle_error"

    return STAGE_SEQUENCE.get(state["current_stage"], END)


def build_pipeline_graph() -> StateGraph:
    """Build the hackathon pipeline state machine.

    Creates a StateGraph with all stage nodes and conditional edges.
    The graph flows: START -> analyze -> ideate -> build -> test_code ->
    deploy -> record -> submit -> END.

    If any node sets an error, the graph routes to handle_error -> END.

    Returns:
        StateGraph builder (not compiled). Call builder.compile() or
        builder.compile(checkpointer=...) to get a runnable graph.
    """
    builder = StateGraph(PipelineGraphState)

    # Add all stage nodes
    builder.add_node("analyze", analyze_node)
    builder.add_node("ideate", ideate_node)
    builder.add_node("build", build_node)
    builder.add_node("test_code", test_node)
    builder.add_node("deploy", deploy_node)
    builder.add_node("record", record_node)
    builder.add_node("submit", submit_node)
    builder.add_node("handle_error", error_handler_node)

    # Entry point: START -> analyze
    builder.add_edge(START, "analyze")

    # Conditional routing after each stage node
    builder.add_conditional_edges("analyze", should_continue)
    builder.add_conditional_edges("ideate", should_continue)
    builder.add_conditional_edges("build", should_continue)
    builder.add_conditional_edges("test_code", should_continue)
    builder.add_conditional_edges("deploy", should_continue)
    builder.add_conditional_edges("record", should_continue)
    builder.add_conditional_edges("submit", should_continue)

    # Error handler always goes to END
    builder.add_edge("handle_error", END)

    return builder
