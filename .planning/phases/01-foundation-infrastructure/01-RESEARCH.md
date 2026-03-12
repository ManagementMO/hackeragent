# Phase 1: Foundation & Infrastructure - Research

**Researched:** 2026-03-11
**Domain:** Database schema, state machine, LLM abstraction, project bootstrapping
**Confidence:** HIGH

## Summary

Phase 1 is a greenfield Python project setup that establishes three pillars: (1) a PostgreSQL-backed database with SQLAlchemy 2.0 async ORM and Alembic migrations for hackathon pipeline state, (2) a finite state machine for pipeline lifecycle management with crash recovery via persistent state transitions, and (3) a LiteLLM-based LLM abstraction layer that allows provider swapping via configuration. The project is bootstrapped with UV, containerized services via Docker Compose, and structured for async-first operation throughout.

All technology choices are locked by user decisions in CONTEXT.md. The ecosystem is mature and well-documented. LangGraph 1.1.x is used for the state machine / graph orchestration with PostgreSQL checkpointing for crash recovery. LiteLLM 1.82.x provides the unified LLM interface. SQLAlchemy 2.0.48 with asyncpg provides the async database layer. This is a well-trodden path in the Python AI/agent ecosystem with high confidence in all components.

**Primary recommendation:** Use `uv init --package` with `src/` layout, async-everywhere architecture, PostgreSQL enum-backed state machine with atomic transitions, and LiteLLM's `acompletion()` wrapped in a thin service class for testability.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Python as primary language -- dominant in AI/agent ecosystem, best library support
- LangGraph (>=0.2) for agent orchestration -- state machines with cycles, checkpointing, parallel execution
- LiteLLM (>=1.40) for unified LLM abstraction -- 100+ providers, fallback chains, cost tracking
- FastAPI (>=0.110) for backend API -- async-native, WebSocket support, auto OpenAPI docs
- PostgreSQL (>=16) as primary data store via Docker Compose
- Redis (>=7.0) included in Docker Compose from day one -- ready for task queue and caching
- SQLAlchemy 2.0 as ORM with async support via asyncpg
- Alembic for database migrations
- Detailed pipeline state model: discovered -> analyzing -> ideating -> building -> testing -> deploying -> recording -> submitting -> submitted -> judging -> won/lost
- Each state transition persisted atomically for crash recovery
- UV (>=0.4) as Python package manager -- fast, modern
- Environment variables for configuration (.env file + os.environ, 12-factor style)
- Dual logging: structured JSON in production, human-readable in development (configurable via env var)

### Claude's Discretion
- Project directory layout (src/ vs flat package -- Claude picks best Python convention)
- Exact state machine transition rules and error states
- Migration strategy and initial schema design
- Docker Compose service configuration details
- Testing framework choice (pytest assumed)
- Linting/formatting setup (ruff assumed per research)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| ORCH-01 | System manages full pipeline lifecycle per hackathon via database-driven state machine (discovered -> submitted) | SQLAlchemy 2.0 async ORM with PostgreSQL enum columns for state, LangGraph StateGraph for transition logic, atomic DB updates for each transition |
| ORCH-04 | System persists all state transitions for crash recovery (resume from exact failure point) | LangGraph AsyncPostgresSaver checkpointer persists graph state at every super-step; SQLAlchemy state column tracks pipeline position; on restart, orchestrator queries DB for in-progress items |
| LLM-01 | System supports multiple LLM providers (Claude, GPT, open-source) via unified abstraction layer | LiteLLM `completion()`/`acompletion()` with model parameter routing (e.g., `anthropic/claude-sonnet-4-20250514`, `openai/gpt-4o`); provider swappable via env var without code changes |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| SQLAlchemy | 2.0.48 | Async ORM for PostgreSQL | Industry standard Python ORM; 2.0 has mature async support via `create_async_engine`; type-safe query API |
| asyncpg | 0.31.0 | Async PostgreSQL driver | Fastest async PG driver; recommended by SQLAlchemy for async operations |
| Alembic | 1.18.4 | Database migrations | Standard migration tool for SQLAlchemy; has built-in async template (`alembic init -t async`) |
| LangGraph | 1.1.1 | State machine / graph orchestration | StateGraph with TypedDict state, conditional edges, checkpointing; production-ready |
| langgraph-checkpoint-postgres | 3.0.4 | PostgreSQL persistence for LangGraph | AsyncPostgresSaver for crash recovery; stores checkpoints at every super-step |
| LiteLLM | 1.82.1 | Unified LLM abstraction | Single `completion()` API for 100+ providers; provider swap via model parameter |
| FastAPI | >=0.115 | Backend API framework | Async-native; needed minimally in Phase 1 but establishes the pattern |
| Pydantic Settings | 2.13.x | Configuration management | Type-safe env var loading; validates config at startup; `.env` file support built-in |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| uvicorn | latest | ASGI server for FastAPI | Running the API server |
| psycopg[binary] | >=3.1 | Sync PostgreSQL driver | Required by Alembic migrations (Alembic runs sync even with async template) and by langgraph-checkpoint-postgres |
| python-dotenv | >=1.0 | .env file loading | Development environment variable loading |
| structlog | >=24.0 | Structured logging | JSON logging in production, human-readable in dev (dual logging requirement) |
| pytest | >=8.0 | Test framework | Unit and integration testing |
| pytest-asyncio | >=0.23 | Async test support | Testing async SQLAlchemy, LangGraph workflows |
| ruff | >=0.3 | Linting and formatting | Replaces flake8, black, isort in one tool |
| mypy | >=1.9 | Type checking | Type safety for complex state machine code |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| structlog | stdlib logging + json formatter | structlog is more ergonomic for structured+human dual output; stdlib requires more boilerplate |
| psycopg | psycopg2 | psycopg (v3) is the modern async-capable version; psycopg2 is legacy sync-only |

**Installation:**
```bash
# Initialize project
uv init --package hackeragent
cd hackeragent

# Core dependencies
uv add sqlalchemy[asyncio] asyncpg alembic psycopg[binary]
uv add langgraph langgraph-checkpoint-postgres
uv add litellm
uv add fastapi uvicorn[standard]
uv add pydantic-settings python-dotenv
uv add structlog

# Dev dependencies
uv add --dev pytest pytest-asyncio pytest-cov ruff mypy
```

## Architecture Patterns

### Recommended Project Structure
```
hackeragent/
├── pyproject.toml
├── uv.lock
├── .python-version
├── .env.example
├── .env                     # gitignored
├── docker-compose.yml
├── alembic.ini
├── alembic/
│   ├── env.py               # async template
│   ├── script.py.mako
│   └── versions/
├── src/
│   └── hackeragent/
│       ├── __init__.py
│       ├── config.py         # Pydantic Settings
│       ├── logging.py        # structlog setup
│       ├── db/
│       │   ├── __init__.py
│       │   ├── engine.py     # create_async_engine, session factory
│       │   ├── base.py       # DeclarativeBase with naming conventions
│       │   └── models/
│       │       ├── __init__.py
│       │       ├── hackathon.py    # Hackathon, HackathonAnalysis
│       │       └── enums.py        # PipelineState enum
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── service.py    # LLM service wrapping LiteLLM
│       │   └── config.py     # Model routing config
│       ├── pipeline/
│       │   ├── __init__.py
│       │   ├── states.py     # LangGraph state definitions (TypedDict)
│       │   ├── graph.py      # StateGraph definition with nodes/edges
│       │   └── nodes.py      # Node functions for state transitions
│       └── api/
│           ├── __init__.py
│           └── app.py        # FastAPI app (minimal in Phase 1)
└── tests/
    ├── __init__.py
    ├── conftest.py           # Shared fixtures (db session, etc.)
    ├── test_db/
    │   ├── test_models.py
    │   └── test_migrations.py
    ├── test_pipeline/
    │   ├── test_states.py
    │   └── test_graph.py
    └── test_llm/
        └── test_service.py
```

**Why `src/` layout:** UV recommends `src/` for packages (`uv init --package`). It prevents accidental imports from the project root during testing, enforces absolute imports, and aligns with Python packaging best practices. For an application that will grow to 10+ phases, this structure prevents import confusion.

### Pattern 1: Async Database Engine and Session Factory

**What:** Centralized async engine and session factory using SQLAlchemy 2.0 async extension.
**When to use:** Every database interaction throughout the project.
**Example:**
```python
# src/hackeragent/db/engine.py
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from hackeragent.config import settings

engine = create_async_engine(
    settings.database_url,  # postgresql+asyncpg://user:pass@localhost:5432/hackeragent
    echo=settings.debug,
    pool_size=5,
    max_overflow=10,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        yield session
```
Source: [SQLAlchemy 2.0 asyncio docs](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)

### Pattern 2: PostgreSQL Enum for Pipeline State

**What:** Python Enum mapped to PostgreSQL native ENUM type for pipeline states.
**When to use:** The hackathon and project status columns.
**Example:**
```python
# src/hackeragent/db/models/enums.py
import enum

class PipelineState(str, enum.Enum):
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
    FAILED = "failed"       # Error state
    PAUSED = "paused"       # Manual pause

# src/hackeragent/db/models/hackathon.py
from sqlalchemy import Column, String, DateTime, Enum as SAEnum, Integer, Text
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import Mapped, mapped_column
from hackeragent.db.base import Base
from hackeragent.db.models.enums import PipelineState
from datetime import datetime

class Hackathon(Base):
    __tablename__ = "hackathons"

    id: Mapped[int] = mapped_column(primary_key=True)
    devpost_url: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    status: Mapped[PipelineState] = mapped_column(
        ENUM(PipelineState, name="pipeline_state", create_type=True),
        default=PipelineState.DISCOVERED,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```
Source: [SQLAlchemy PostgreSQL ENUM docs](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html), verified against [community best practices](https://medium.com/uncountable-engineering/coherent-python-and-postgresql-enums-using-sqlalchemy-3bb23d9d369a)

### Pattern 3: Atomic State Transitions

**What:** State transitions as atomic database updates with optimistic locking to prevent race conditions.
**When to use:** Every pipeline state change.
**Example:**
```python
# src/hackeragent/pipeline/transitions.py
from sqlalchemy import update, select
from sqlalchemy.ext.asyncio import AsyncSession
from hackeragent.db.models.hackathon import Hackathon
from hackeragent.db.models.enums import PipelineState
from datetime import datetime

# Valid transitions mapping
VALID_TRANSITIONS: dict[PipelineState, list[PipelineState]] = {
    PipelineState.DISCOVERED: [PipelineState.ANALYZING, PipelineState.FAILED],
    PipelineState.ANALYZING: [PipelineState.IDEATING, PipelineState.FAILED],
    PipelineState.IDEATING: [PipelineState.BUILDING, PipelineState.FAILED],
    PipelineState.BUILDING: [PipelineState.TESTING, PipelineState.FAILED],
    PipelineState.TESTING: [PipelineState.DEPLOYING, PipelineState.BUILDING, PipelineState.FAILED],
    PipelineState.DEPLOYING: [PipelineState.RECORDING, PipelineState.FAILED],
    PipelineState.RECORDING: [PipelineState.SUBMITTING, PipelineState.FAILED],
    PipelineState.SUBMITTING: [PipelineState.SUBMITTED, PipelineState.FAILED],
    PipelineState.SUBMITTED: [PipelineState.JUDGING],
    PipelineState.JUDGING: [PipelineState.WON, PipelineState.LOST],
    PipelineState.FAILED: [PipelineState.DISCOVERED],  # retry from start
}

async def transition_state(
    session: AsyncSession,
    hackathon_id: int,
    from_state: PipelineState,
    to_state: PipelineState,
) -> bool:
    """Atomically transition a hackathon's pipeline state.

    Returns True if transition succeeded, False if state changed since read (optimistic lock).
    """
    if to_state not in VALID_TRANSITIONS.get(from_state, []):
        raise ValueError(f"Invalid transition: {from_state} -> {to_state}")

    result = await session.execute(
        update(Hackathon)
        .where(Hackathon.id == hackathon_id, Hackathon.status == from_state)
        .values(status=to_state, updated_at=datetime.utcnow())
    )
    await session.commit()
    return result.rowcount == 1  # True if row matched (optimistic lock passed)
```

### Pattern 4: LiteLLM Service Wrapper

**What:** A thin async service class wrapping LiteLLM for testability and configuration.
**When to use:** Every LLM interaction.
**Example:**
```python
# src/hackeragent/llm/service.py
import litellm
from litellm import acompletion
from hackeragent.config import settings

class LLMService:
    """Provider-agnostic LLM service. Provider is swapped via config, not code."""

    def __init__(self, default_model: str | None = None):
        self.default_model = default_model or settings.llm_default_model
        # LiteLLM reads API keys from env vars automatically:
        #   ANTHROPIC_API_KEY, OPENAI_API_KEY, etc.

    async def complete(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Send a chat completion request. Returns the response text."""
        response = await acompletion(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def complete_json(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
    ) -> str:
        """Send a completion request expecting JSON response."""
        response = await acompletion(
            model=model or self.default_model,
            messages=messages,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content
```
Source: [LiteLLM docs](https://docs.litellm.ai/docs/), verified via [PyPI](https://pypi.org/project/litellm/)

### Pattern 5: Pydantic Settings Configuration

**What:** Type-safe configuration from environment variables with validation at startup.
**When to use:** All configuration throughout the project.
**Example:**
```python
# src/hackeragent/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="HACKERAGENT_",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/hackeragent"
    database_url_sync: str = "postgresql+psycopg://postgres:postgres@localhost:5432/hackeragent"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM
    llm_default_model: str = "anthropic/claude-sonnet-4-20250514"

    # Application
    debug: bool = False
    log_format: str = "json"  # "json" for production, "console" for development
    environment: str = "development"

settings = Settings()
```
Source: [Pydantic Settings docs](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)

### Pattern 6: Alembic Async Migration Setup

**What:** Alembic configured with the async template for asyncpg compatibility.
**When to use:** Database schema creation and all future migrations.
**Example:**
```bash
# Initialize with async template
alembic init -t async alembic
```

Key `env.py` modifications:
```python
# alembic/env.py (key sections)
from hackeragent.db.base import Base
from hackeragent.config import settings

# Set target metadata for autogenerate
target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = settings.database_url_sync  # Alembic needs sync URL
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()
```
Source: [Alembic async template](https://github.com/sqlalchemy/alembic/blob/main/alembic/templates/async/env.py), [Alembic tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)

### Anti-Patterns to Avoid

- **Sync database calls in async code:** Never use synchronous SQLAlchemy engine in async contexts. Always use `create_async_engine` and `AsyncSession`. Alembic is the ONE exception -- it runs migrations synchronously via `connection.run_sync()`.
- **Global mutable state for configuration:** Use Pydantic Settings singleton, not scattered `os.environ.get()` calls. Fail fast on missing config at startup.
- **Direct LiteLLM calls scattered through code:** Wrap in a service class. This enables mocking in tests and provides a single place to add logging, cost tracking, and retry logic.
- **String-based state comparisons:** Use the Python Enum for pipeline states, never raw strings like `status == "building"`. The Enum provides type safety and prevents typos.
- **Missing reducers in LangGraph parallel nodes:** If multiple nodes update the same state key concurrently, you MUST define a reducer function or you get `InvalidUpdateError`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| LLM provider abstraction | Custom provider wrappers for each LLM | LiteLLM `completion()` / `acompletion()` | LiteLLM handles 100+ providers, auth patterns, response normalization, token counting, cost tracking |
| Database migrations | Manual SQL scripts or custom migration runner | Alembic with async template | Alembic handles autogenerate from models, up/down migrations, migration history, concurrent migration safety |
| State machine persistence | Custom checkpoint/resume logic | LangGraph AsyncPostgresSaver | Handles checkpoint storage, super-step tracking, pending writes preservation on node failure, resume from failure point |
| Configuration management | Custom env var parsing with os.environ | Pydantic Settings | Type validation, nested config, `.env` file support, default values, fail-fast on bad config |
| Structured logging | Custom JSON formatter | structlog | Handles context binding, processor chain, dev vs prod output formatting, async-safe |
| Async PostgreSQL | Thread pool wrapping sync drivers | asyncpg via SQLAlchemy async | Native async PostgreSQL protocol; no thread pool overhead; connection pooling built in |

**Key insight:** Every component in this phase has a battle-tested library solution. The value of Phase 1 is in WIRING these together correctly, not building custom versions of any of them.

## Common Pitfalls

### Pitfall 1: Alembic URL Mismatch with Async Driver
**What goes wrong:** Alembic's `alembic.ini` defaults to a sync connection string. Using `postgresql+asyncpg://` in `alembic.ini` causes errors because Alembic's CLI runs synchronously.
**Why it happens:** The async template handles this internally, but developers often override the URL in `alembic.ini` with the async URL.
**How to avoid:** Set the URL programmatically in `env.py` from your Pydantic Settings, using the sync URL (`postgresql+psycopg://`). Never hardcode the async URL in `alembic.ini`. The async engine in `env.py` is created via `async_engine_from_config` which handles the async wrapping.
**Warning signs:** `TypeError: 'async for' requires an object with __aiter__ method` during `alembic upgrade head`.

### Pitfall 2: PostgreSQL ENUM Migration Gotchas
**What goes wrong:** Adding new values to a PostgreSQL ENUM via Alembic fails or produces incorrect migrations.
**Why it happens:** PostgreSQL ENUMs are types, not columns. Alembic's autogenerate doesn't handle ENUM value additions well. Adding a new state to the Python Enum doesn't automatically update the DB ENUM.
**How to avoid:** For ENUM changes, write manual migration steps using `op.execute("ALTER TYPE pipeline_state ADD VALUE 'new_state'")`. Test every migration on a fresh database AND on a database with existing data.
**Warning signs:** `ProgrammingError: invalid input value for enum pipeline_state: "new_state"`.

### Pitfall 3: LangGraph Checkpointer Setup() Forgetting
**What goes wrong:** `AsyncPostgresSaver.from_conn_string()` works but checkpoints aren't stored.
**Why it happens:** Must call `await checkpointer.setup()` to create required database tables. This is easy to forget.
**How to avoid:** Always call `.setup()` immediately after creating the checkpointer. Consider adding it to application startup.
**Warning signs:** `UndefinedTableError` or silent failures when invoking the graph.

### Pitfall 4: LangGraph Node Re-execution on Resume
**What goes wrong:** Side effects (API calls, database writes) execute twice after crash recovery.
**Why it happens:** When LangGraph resumes from a checkpoint, it re-executes the node that was interrupted from the beginning, not from the point of interruption.
**How to avoid:** Design node functions to be idempotent. Check if work was already done before doing it again. Use database upserts instead of inserts. Never place irreversible side effects before interrupt points.
**Warning signs:** Duplicate database records, duplicate API calls after recovery.

### Pitfall 5: asyncpg and psycopg Confusion
**What goes wrong:** Import errors or wrong driver used in wrong context.
**Why it happens:** The project needs BOTH: asyncpg for the async application runtime AND psycopg (v3) for Alembic migrations and for langgraph-checkpoint-postgres.
**How to avoid:** Use `postgresql+asyncpg://` for the application engine and `postgresql+psycopg://` for Alembic. Document both URLs in settings. Install `psycopg[binary]` (not psycopg2).
**Warning signs:** `ModuleNotFoundError: No module named 'psycopg'` when running Alembic.

### Pitfall 6: LiteLLM API Key Environment Variables
**What goes wrong:** LiteLLM calls fail with authentication errors despite correct configuration.
**Why it happens:** LiteLLM expects specific env var names per provider: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`. Using custom prefixed names (like `HACKERAGENT_ANTHROPIC_API_KEY`) won't be picked up by LiteLLM automatically.
**How to avoid:** Set LLM API keys WITHOUT a prefix in `.env`. Or explicitly pass `api_key` parameter to `completion()`. Document which env vars LiteLLM expects.
**Warning signs:** `AuthenticationError` despite having keys in `.env`.

## Code Examples

### Docker Compose for Development

```yaml
# docker-compose.yml
# Source: community best practices for PostgreSQL 16 + Redis 7
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: hackeragent
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  postgres_data:
  redis_data:
```

### LangGraph State Machine Skeleton for Pipeline

```python
# src/hackeragent/pipeline/states.py
from typing import TypedDict, Annotated
from langgraph.graph import add_messages

class PipelineGraphState(TypedDict):
    """State for the hackathon pipeline graph."""
    hackathon_id: int
    current_stage: str
    error: str | None
    retry_count: int

# src/hackeragent/pipeline/graph.py
from langgraph.graph import StateGraph, START, END
from hackeragent.pipeline.states import PipelineGraphState

def should_continue(state: PipelineGraphState) -> str:
    """Route to next stage or handle error."""
    if state.get("error"):
        return "handle_error"
    # Map current_stage to next node
    stage_sequence = {
        "discovered": "analyze",
        "analyzing": "ideate",
        # ... remaining stages added in later phases
    }
    return stage_sequence.get(state["current_stage"], END)

def build_pipeline_graph() -> StateGraph:
    """Build the hackathon pipeline state machine."""
    builder = StateGraph(PipelineGraphState)

    # Add nodes (stub implementations in Phase 1)
    builder.add_node("analyze", analyze_node)
    builder.add_node("ideate", ideate_node)
    builder.add_node("handle_error", error_handler_node)

    # Entry point
    builder.add_edge(START, "analyze")

    # Conditional routing after each node
    builder.add_conditional_edges("analyze", should_continue)
    builder.add_conditional_edges("ideate", should_continue)
    builder.add_edge("handle_error", END)

    return builder
```

### AsyncPostgresSaver Integration

```python
# src/hackeragent/pipeline/checkpointer.py
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from hackeragent.config import settings

async def get_checkpointer() -> AsyncPostgresSaver:
    """Create and setup the PostgreSQL checkpointer for crash recovery."""
    # Note: langgraph-checkpoint-postgres uses psycopg (not asyncpg)
    # Connection string must be plain postgresql:// (psycopg default)
    checkpointer = AsyncPostgresSaver.from_conn_string(
        settings.database_url_sync.replace("postgresql+psycopg://", "postgresql://")
    )
    await checkpointer.setup()  # Creates checkpoint tables if not exist
    return checkpointer

async def compile_pipeline():
    """Compile the pipeline graph with persistence."""
    from hackeragent.pipeline.graph import build_pipeline_graph

    builder = build_pipeline_graph()
    checkpointer = await get_checkpointer()
    graph = builder.compile(checkpointer=checkpointer)
    return graph

# Invoking with thread_id for crash recovery
async def run_pipeline(hackathon_id: int):
    graph = await compile_pipeline()
    config = {"configurable": {"thread_id": f"hackathon-{hackathon_id}"}}
    result = await graph.ainvoke(
        {"hackathon_id": hackathon_id, "current_stage": "discovered"},
        config=config,
    )
    return result
```

### Database Base Class with Naming Conventions

```python
# src/hackeragent/db/base.py
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass
from sqlalchemy import MetaData

# Naming conventions for consistent constraint names across migrations
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=convention)
```
Source: [SQLAlchemy naming convention docs](https://docs.sqlalchemy.org/en/20/core/constraints.html#configuring-constraint-naming-conventions)

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| SQLAlchemy 1.x sync ORM | SQLAlchemy 2.0 async with `Mapped[]` type hints | 2023 (SA 2.0 release) | Full async support; type-safe columns; `expire_on_commit=False` needed for async |
| psycopg2 sync driver | asyncpg (async) + psycopg v3 (sync/async) | 2022-2023 | asyncpg is 2-5x faster for async; psycopg v3 supports both sync and async |
| LangGraph 0.1.x | LangGraph 1.1.x (current) | 2025 | Significant API evolution; `config_schema` deprecated in 0.6.0; v2 streaming format in 1.1 |
| Raw os.environ + dotenv | Pydantic Settings v2 | 2023 | Type validation at startup; nested config; built-in `.env` support |
| pip + requirements.txt | UV with pyproject.toml + uv.lock | 2024-2025 | 10-100x faster; deterministic lockfile; integrated Python version management |
| flake8 + black + isort | ruff | 2023-2024 | Single tool, Rust-powered, 10-100x faster |

**Deprecated/outdated:**
- LangGraph 0.1.x API: `config_schema` parameter deprecated in v0.6.0; use `StateGraph` constructor directly
- psycopg2: Legacy sync-only driver; use `psycopg[binary]` (v3) for new projects
- Poetry: Still works but UV is significantly faster and now the recommended choice for new Python projects
- SQLAlchemy `Column()` syntax: Use `Mapped[]` with `mapped_column()` for type-safe column definitions in SA 2.0

## Open Questions

1. **LangGraph checkpoint-postgres connection management**
   - What we know: AsyncPostgresSaver requires psycopg (not asyncpg). Connection string format differs from the application's.
   - What's unclear: Whether the checkpointer connection pool should be separate from or shared with the application's pool. The docs suggest using `from_conn_string` which creates its own pool.
   - Recommendation: Use separate connection -- `from_conn_string` with the sync-format URL. Keep simple; optimize pooling only if performance issues arise.

2. **ENUM migration strategy for future state additions**
   - What we know: PostgreSQL ENUM alterations require `ALTER TYPE ... ADD VALUE`. Alembic autogenerate doesn't handle this.
   - What's unclear: Whether to start with a VARCHAR + CHECK constraint instead of native ENUM to avoid migration pain.
   - Recommendation: Use native PostgreSQL ENUM for type safety and query performance. Add a note in the ENUM model reminding developers to write manual migration for new values. The set of pipeline states is expected to be relatively stable.

3. **LangGraph graph structure for Phase 1 scope**
   - What we know: Phase 1 needs the state machine skeleton; full agent implementations come in later phases.
   - What's unclear: How much of the graph to build now vs. stub out.
   - Recommendation: Build the full graph structure (all nodes, all edges, all transitions) but implement nodes as stubs that just update state. This validates the state machine design without requiring agent logic. Later phases fill in real implementations.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >= 8.0 + pytest-asyncio >= 0.23 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` section (created in Wave 0) |
| Quick run command | `uv run pytest tests/ -x --timeout=30` |
| Full suite command | `uv run pytest tests/ -v --timeout=60` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ORCH-01 | Hackathon created in DB, moved through pipeline states (discovered -> ... -> submitted) | integration | `uv run pytest tests/test_pipeline/test_states.py -x` | No -- Wave 0 |
| ORCH-01 | Each state transition persisted | unit | `uv run pytest tests/test_db/test_models.py::test_state_transitions -x` | No -- Wave 0 |
| ORCH-01 | Invalid state transitions rejected | unit | `uv run pytest tests/test_pipeline/test_states.py::test_invalid_transitions -x` | No -- Wave 0 |
| ORCH-04 | Crash recovery: resume from last recorded state | integration | `uv run pytest tests/test_pipeline/test_graph.py::test_crash_recovery -x` | No -- Wave 0 |
| ORCH-04 | State transitions persisted atomically (no partial writes) | integration | `uv run pytest tests/test_db/test_models.py::test_atomic_transitions -x` | No -- Wave 0 |
| LLM-01 | LLM prompt sent and response received | integration | `uv run pytest tests/test_llm/test_service.py::test_completion -x` | No -- Wave 0 |
| LLM-01 | Provider swappable via configuration | unit | `uv run pytest tests/test_llm/test_service.py::test_provider_swap -x` | No -- Wave 0 |
| - | Migrations run cleanly on fresh DB | integration | `uv run pytest tests/test_db/test_migrations.py -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/ -x --timeout=30`
- **Per wave merge:** `uv run pytest tests/ -v --timeout=60`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `pyproject.toml` -- `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`
- [ ] `tests/conftest.py` -- shared fixtures: async DB session factory, test database URL, LLM mock
- [ ] `tests/test_db/test_models.py` -- model creation and state transition tests
- [ ] `tests/test_db/test_migrations.py` -- `alembic upgrade head` on fresh DB
- [ ] `tests/test_pipeline/test_states.py` -- valid/invalid transition matrix tests
- [ ] `tests/test_pipeline/test_graph.py` -- LangGraph graph compilation and checkpointer tests
- [ ] `tests/test_llm/test_service.py` -- LLM service with mocked LiteLLM calls
- [ ] Framework install: `uv add --dev pytest pytest-asyncio pytest-cov`

## Sources

### Primary (HIGH confidence)
- [SQLAlchemy 2.0 asyncio docs](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) -- async engine, session factory patterns
- [Alembic 1.18.4 docs](https://alembic.sqlalchemy.org/en/latest/tutorial.html) -- migration setup, async template
- [Alembic async template source](https://github.com/sqlalchemy/alembic/blob/main/alembic/templates/async/env.py) -- official env.py template
- [LiteLLM docs](https://docs.litellm.ai/docs/) -- completion API, provider configuration
- [Pydantic Settings docs](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) -- env var configuration
- [UV docs](https://docs.astral.sh/uv/guides/projects/) -- project setup, `uv init --package`
- [LangGraph PyPI](https://pypi.org/project/langgraph/) -- version 1.1.1, March 11, 2026
- [LiteLLM PyPI](https://pypi.org/project/litellm/) -- version 1.82.1, March 10, 2026
- [SQLAlchemy PyPI](https://pypi.org/project/SQLAlchemy/) -- version 2.0.48, March 2, 2026
- [Alembic PyPI](https://pypi.org/project/alembic/) -- version 1.18.4, February 10, 2026
- [asyncpg PyPI](https://pypi.org/project/asyncpg/) -- version 0.31.0, November 24, 2025
- [langgraph-checkpoint-postgres PyPI](https://pypi.org/project/langgraph-checkpoint-postgres/) -- version 3.0.4, January 31, 2026

### Secondary (MEDIUM confidence)
- [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) -- StateGraph API patterns verified against PyPI version
- [LangGraph persistence docs](https://docs.langchain.com/oss/javascript/langgraph/persistence) -- checkpointing concepts (JS docs, but concepts apply to Python)
- [LangGraph cheatsheet gotchas](https://sumanmichael.github.io/langgraph-cheatsheet/cheatsheet/faqs-gotchas/) -- verified common pitfalls
- [FastAPI Settings docs](https://fastapi.tiangolo.com/advanced/settings/) -- Pydantic Settings integration with FastAPI
- [SQLAlchemy PostgreSQL ENUM](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html) -- PostgreSQL-specific dialect docs

### Tertiary (LOW confidence)
- LangGraph checkpoint-postgres connection string format -- inferred from psycopg requirements, needs validation during implementation
- structlog version -- assumed latest from training data, verify via `uv add structlog`

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all versions verified via PyPI as of March 2026; mature ecosystem
- Architecture: HIGH -- patterns are well-established (async SQLAlchemy, Pydantic Settings, LiteLLM wrapper); verified against official docs
- Pitfalls: HIGH -- pitfalls documented from official sources, community cheatsheets, and known integration issues
- LangGraph state machine: MEDIUM -- API has evolved rapidly (0.1 -> 0.2 -> 1.0 -> 1.1); patterns verified but specific method signatures should be confirmed against latest docs during implementation

**Research date:** 2026-03-11
**Valid until:** 2026-04-10 (30 days -- stack is mature and stable)
