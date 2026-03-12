---
phase: 1
slug: foundation-infrastructure
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-11
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >= 8.0 + pytest-asyncio >= 0.23 |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` section (created in Wave 0) |
| **Quick run command** | `uv run pytest tests/ -x --timeout=30` |
| **Full suite command** | `uv run pytest tests/ -v --timeout=60` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/ -x --timeout=30`
- **After every plan wave:** Run `uv run pytest tests/ -v --timeout=60`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | ORCH-01 | integration | `uv run pytest tests/test_pipeline/test_states.py -x` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | ORCH-01 | unit | `uv run pytest tests/test_db/test_models.py::test_state_transitions -x` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 1 | ORCH-01 | unit | `uv run pytest tests/test_pipeline/test_states.py::test_invalid_transitions -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | ORCH-04 | integration | `uv run pytest tests/test_pipeline/test_graph.py::test_crash_recovery -x` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 1 | ORCH-04 | integration | `uv run pytest tests/test_db/test_models.py::test_atomic_transitions -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 1 | LLM-01 | integration | `uv run pytest tests/test_llm/test_service.py::test_completion -x` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 1 | LLM-01 | unit | `uv run pytest tests/test_llm/test_service.py::test_provider_swap -x` | ❌ W0 | ⬜ pending |
| 01-04-01 | 01 | 1 | - | integration | `uv run pytest tests/test_db/test_migrations.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `pyproject.toml` — `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`
- [ ] `tests/conftest.py` — shared fixtures: async DB session factory, test database URL, LLM mock
- [ ] `tests/test_db/test_models.py` — model creation and state transition tests
- [ ] `tests/test_db/test_migrations.py` — `alembic upgrade head` on fresh DB
- [ ] `tests/test_pipeline/test_states.py` — valid/invalid transition matrix tests
- [ ] `tests/test_pipeline/test_graph.py` — LangGraph graph compilation and checkpointer tests
- [ ] `tests/test_llm/test_service.py` — LLM service with mocked LiteLLM calls
- [ ] Framework install: `uv add --dev pytest pytest-asyncio pytest-cov`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Docker Compose brings up PostgreSQL + Redis | - | Requires Docker daemon | Run `docker compose up -d`, verify both services healthy |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
