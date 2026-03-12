# Phase 1: Foundation & Infrastructure - Context

**Gathered:** 2026-03-11
**Status:** Ready for planning

<domain>
## Phase Boundary

Database schema, orchestrator state machine skeleton, and provider-agnostic LLM abstraction layer. This phase delivers the persistent foundation that all subsequent agents and pipeline stages build on. No hackathon-specific logic — just the infrastructure to move entries through states, talk to LLMs, and recover from crashes.

</domain>

<decisions>
## Implementation Decisions

### Language & Framework
- Python as primary language — dominant in AI/agent ecosystem, best library support
- LangGraph (>=0.2) for agent orchestration — state machines with cycles, checkpointing, parallel execution
- LiteLLM (>=1.40) for unified LLM abstraction — 100+ providers, fallback chains, cost tracking
- FastAPI (>=0.110) for backend API — async-native, WebSocket support, auto OpenAPI docs

### Database & State
- PostgreSQL (>=16) as primary data store via Docker Compose
- Redis (>=7.0) included in Docker Compose from day one — ready for task queue and caching
- SQLAlchemy 2.0 as ORM with async support via asyncpg
- Alembic for database migrations
- Detailed pipeline state model: discovered → analyzing → ideating → building → testing → deploying → recording → submitting → submitted → judging → won/lost
- Each state transition persisted atomically for crash recovery

### Project Structure
- UV (>=0.4) as Python package manager — fast, modern
- Environment variables for configuration (.env file + os.environ, 12-factor style)
- Dual logging: structured JSON in production, human-readable in development (configurable via env var)

### Claude's Discretion
- Project directory layout (src/ vs flat package — Claude picks best Python convention)
- Exact state machine transition rules and error states
- Migration strategy and initial schema design
- Docker Compose service configuration details
- Testing framework choice (pytest assumed)
- Linting/formatting setup (ruff assumed per research)

</decisions>

<specifics>
## Specific Ideas

- Docker Compose should bring up PostgreSQL + Redis with a single command
- LLM abstraction must allow swapping providers via config without code changes (core constraint from PROJECT.md)
- State machine should support crash recovery — resume from last recorded state without data loss
- Research flagged LangGraph API instability between 0.1.x and 0.2.x — verify current stable API during implementation

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project

### Established Patterns
- None — this phase establishes the foundational patterns

### Integration Points
- Database schema will be consumed by every subsequent phase (Discovery through Dashboard)
- LLM abstraction will be called by Analysis, Ideation, Build, Video, and Submission agents
- State machine will be the backbone of pipeline orchestration (Phase 9 hardens it)

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-foundation-infrastructure*
*Context gathered: 2026-03-11*
