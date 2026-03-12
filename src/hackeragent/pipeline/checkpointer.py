"""PostgreSQL-backed checkpointer for LangGraph crash recovery.

Uses AsyncPostgresSaver from langgraph-checkpoint-postgres to persist
graph state at every super-step. This enables crash recovery: if the
pipeline is interrupted, it can resume from the last checkpointed state
rather than starting over.

CRITICAL (from RESEARCH Pitfall 3): Always call `await checkpointer.setup()`
after creation to ensure checkpoint tables exist in PostgreSQL.

NOTE: AsyncPostgresSaver.from_conn_string() returns an async context manager.
All functions that use the checkpointer must operate within its context to
keep the database connection alive during graph execution.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from hackeragent.config import settings
from hackeragent.pipeline.graph import build_pipeline_graph
from hackeragent.pipeline.states import PipelineGraphState


def _get_conn_string() -> str:
    """Get the PostgreSQL connection string for the checkpointer.

    Converts the sync database URL from postgresql+psycopg:// format
    to plain postgresql:// format that psycopg expects.
    """
    return settings.database_url_sync.replace(
        "postgresql+psycopg://", "postgresql://"
    )


@asynccontextmanager
async def get_checkpointer() -> AsyncIterator[AsyncPostgresSaver]:
    """Context manager for the PostgreSQL checkpointer with proper cleanup.

    The checkpointer connection must remain alive for the duration of
    graph execution, so this is a context manager. Usage:

        async with get_checkpointer() as checkpointer:
            graph = builder.compile(checkpointer=checkpointer)
            await graph.ainvoke(...)

    Yields:
        Configured AsyncPostgresSaver with checkpoint tables created.
    """
    conn_string = _get_conn_string()
    async with AsyncPostgresSaver.from_conn_string(conn_string) as checkpointer:
        # CRITICAL: Must call setup() to create checkpoint tables.
        # Without this, checkpoints silently fail to persist.
        await checkpointer.setup()
        yield checkpointer


@asynccontextmanager
async def compile_pipeline() -> AsyncIterator[Any]:
    """Context manager that compiles the pipeline graph with PostgreSQL checkpointer.

    The compiled graph must be used within this context to keep the
    checkpointer connection alive.

    Usage:
        async with compile_pipeline() as graph:
            result = await graph.ainvoke(state, config=config)

    Yields:
        Compiled LangGraph graph with checkpointer attached.
    """
    builder = build_pipeline_graph()
    async with get_checkpointer() as checkpointer:
        graph = builder.compile(checkpointer=checkpointer)
        yield graph


async def run_pipeline(hackathon_id: int) -> PipelineGraphState:
    """Run the full hackathon pipeline with crash recovery.

    Uses the hackathon_id as the thread_id for checkpointing, so each
    hackathon has its own checkpoint history. If the pipeline is interrupted,
    calling this again with the same hackathon_id will resume from the
    last checkpoint.

    Args:
        hackathon_id: ID of the hackathon to process.

    Returns:
        Final pipeline state after all stages complete.
    """
    async with compile_pipeline() as graph:
        config = {"configurable": {"thread_id": f"hackathon-{hackathon_id}"}}

        result = await graph.ainvoke(
            {
                "hackathon_id": hackathon_id,
                "current_stage": "discovered",
                "error": None,
                "retry_count": 0,
            },
            config=config,
        )
        return result
