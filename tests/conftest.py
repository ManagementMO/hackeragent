"""Shared test fixtures for HackerAgent test suite."""

import os
from collections.abc import AsyncGenerator

import pytest
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from hackeragent.db.base import Base

# Import all models to register them with Base.metadata
import hackeragent.db.models  # noqa: F401

# Use test database URL from env, or default to localhost
TEST_DATABASE_URL = os.environ.get(
    "HACKERAGENT_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/hackeragent",
)

# Module-level flag to track if schema has been set up
_schema_initialized = False


@pytest.fixture
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    """Create a test database engine."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest.fixture
async def setup_database(test_engine: AsyncEngine) -> AsyncGenerator[None, None]:
    """Create all tables before tests.

    Uses a module-level flag to only recreate the schema once per test session
    for performance, while still being function-scoped to avoid event loop issues.
    """
    global _schema_initialized
    if not _schema_initialized:
        async with test_engine.begin() as conn:
            # Drop existing tables and enum types for a clean slate
            await conn.execute(text("DROP SCHEMA public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
            await conn.run_sync(Base.metadata.create_all)
        _schema_initialized = True
    yield


@pytest.fixture
async def db_session(
    test_engine: AsyncEngine, setup_database: None
) -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session with savepoint-based rollback for test isolation.

    Uses the pattern from SQLAlchemy docs for testing with rollback:
    - Start a connection-level transaction
    - Create a savepoint (nested transaction)
    - If code under test calls session.commit(), it only commits the savepoint
    - After the test, rollback the outer transaction to undo everything
    """
    connection = await test_engine.connect()
    transaction = await connection.begin()

    session_factory = async_sessionmaker(
        bind=connection,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    session = session_factory()

    # Begin a nested/savepoint transaction that the test code operates within.
    # When the tested code calls session.commit(), it commits the savepoint,
    # not the outer transaction.
    nested = await connection.begin_nested()

    # Restart savepoints when the code under test commits.
    @event.listens_for(session.sync_session, "after_transaction_end")
    def restart_savepoint(session_inner, transaction_inner):
        if transaction_inner.nested and not transaction_inner._parent.nested:
            # The savepoint was committed -- start a new one
            nonlocal nested
            nested = connection.sync_connection.begin_nested()

    yield session

    await session.close()
    await transaction.rollback()
    await connection.close()
