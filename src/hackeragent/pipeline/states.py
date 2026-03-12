"""LangGraph state definition for the hackathon pipeline graph.

This TypedDict defines the state that flows through every node in the
pipeline graph. LangGraph uses it for type checking and state management.
"""

from __future__ import annotations

from typing import TypedDict


class PipelineGraphState(TypedDict):
    """State for the hackathon pipeline graph.

    Every node receives this state dict and returns an updated version.
    LangGraph manages merging the updates back into the graph state.

    Attributes:
        hackathon_id: ID of the hackathon being processed.
        current_stage: Current pipeline stage (maps to PipelineState enum values).
        error: Error message if the pipeline encountered a failure, None otherwise.
        retry_count: Number of times this pipeline has been retried after failure.
    """

    hackathon_id: int
    current_stage: str
    error: str | None
    retry_count: int
