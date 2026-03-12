"""Pipeline state enum for hackathon lifecycle management."""

import enum


class PipelineState(str, enum.Enum):
    """All possible states in the hackathon processing pipeline.

    The happy path flows: DISCOVERED -> ANALYZING -> IDEATING -> BUILDING ->
    TESTING -> DEPLOYING -> RECORDING -> SUBMITTING -> SUBMITTED -> JUDGING ->
    WON or LOST.

    FAILED and PAUSED are special states reachable from most active states.
    """

    DISCOVERED = "discovered"
    ANALYZING = "analyzing"
    IDEATING = "ideating"
    BUILDING = "building"
    TESTING = "testing"
    DEPLOYING = "deploying"
    RECORDING = "recording"
    SUBMITTING = "submitting"
    SUBMITTED = "submitted"
    JUDGING = "judging"
    WON = "won"
    LOST = "lost"
    FAILED = "failed"
    PAUSED = "paused"
