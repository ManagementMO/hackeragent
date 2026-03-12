"""Pipeline state and data quality enums for hackathon lifecycle management."""

import enum


class DataQualityFlag(enum.IntFlag):
    """Bitflag for per-field data quality tracking on scraped hackathons.

    Stored as an integer column on the Hackathon model. COMPLETE (0) means
    all expected sections have data. Each flag indicates a missing section.

    Usage:
        flags = DataQualityFlag.MISSING_PRIZES | DataQualityFlag.MISSING_SPONSORS
        hackathon.data_quality = int(flags)
        if DataQualityFlag(hackathon.data_quality) & DataQualityFlag.MISSING_PRIZES:
            ...
    """

    COMPLETE = 0
    MISSING_PRIZES = enum.auto()
    MISSING_SPONSORS = enum.auto()
    MISSING_TIMELINE = enum.auto()
    MISSING_JUDGING = enum.auto()
    MISSING_RULES = enum.auto()
    MISSING_DESCRIPTION = enum.auto()
    PARSE_ERROR = enum.auto()
    STALE_DATA = enum.auto()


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
