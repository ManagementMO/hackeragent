---
status: diagnosed
phase: 02-discovery-engine
source: [02-01-SUMMARY.md, 02-02-SUMMARY.md, 02-03-SUMMARY.md, 02-04-SUMMARY.md]
started: 2026-03-12T18:10:00Z
updated: 2026-03-12T18:45:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server. Run `uv run alembic upgrade head` then start the app. Server boots without errors, Alembic migration completes, and `GET /api/scraper/health` returns a JSON response (any status).
result: issue
reported: "alembic upgrade head fails with 'type pipeline_state already exists' because DB was populated by tests without Alembic version tracking. After running 'alembic stamp head', upgrade succeeds. App boots fine, scheduler starts, health endpoint responds correctly."
severity: minor

### 2. Full Test Suite Passes
expected: Run `uv run pytest` from project root. All 245 tests pass with zero failures or errors.
result: issue
reported: "235 passed, 4 failed, 6 errors. All 10 failures are in tests/test_llm/test_service.py (Phase 1 LLM service) due to litellm circular import bug (AttributeError: module 'litellm' has no attribute 'utils'). All 193 Phase 2 scraper/db tests pass with zero failures."
severity: minor

### 3. Scraper Health Endpoint
expected: With app running, `GET /api/scraper/health` returns JSON with last_run info (or null if no runs yet), next_scheduled_run time, and scrape configuration details.
result: pass

### 4. Manual Scrape Trigger
expected: With app running, `POST /api/scraper/trigger` returns HTTP 202 Accepted with a message confirming the scrape was queued. A background scrape begins (check logs for scrape activity).
result: pass

### 5. Pydantic Model Validation
expected: Run `uv run python -c "from hackeragent.scraper.models import ScrapedHackathon; print(ScrapedHackathon.model_fields.keys())"`. Prints field names including title, url, prizes, sponsors, timeline_events, judging_criteria, themes, etc.
result: pass

### 6. Database Models Load
expected: Run `uv run python -c "from hackeragent.db.models import Prize, Sponsor, TimelineEvent, JudgingCriteria, ScrapeRun; print('All models imported OK')"`. Prints confirmation without ImportError.
result: pass

### 7. Deadline Evaluation Available
expected: Run `uv run python -c "from hackeragent.scraper import has_sufficient_lead_time, get_submission_deadline; print('Deadline functions available')"`. Prints confirmation without ImportError.
result: pass

## Summary

total: 7
passed: 5
issues: 2
pending: 0
skipped: 0

## Gaps

- truth: "Alembic upgrade head completes without errors on dev database"
  status: failed
  reason: "User reported: alembic upgrade head fails with 'type pipeline_state already exists' because DB was populated by tests without Alembic version tracking. After running 'alembic stamp head', upgrade succeeds."
  severity: minor
  test: 1
  root_cause: "Initial Alembic migration (f1b34fb8e4bf) uses postgresql.ENUM(..., name='pipeline_state') inside op.create_table() without checkfirst=True. When tests run first via Base.metadata.create_all(), the type already exists but alembic_version is empty, so upgrade tries to recreate it."
  artifacts:
    - path: "alembic/versions/f1b34fb8e4bf_initial_schema.py"
      issue: "upgrade() creates pipeline_state enum unconditionally without IF NOT EXISTS guard"
    - path: "src/hackeragent/db/models/hackathon.py"
      issue: "ENUM(PipelineState, create_type=True) causes create_all to materialize type independently of Alembic"
    - path: "tests/conftest.py"
      issue: "setup_database fixture calls Base.metadata.create_all without stamping alembic_version"
  missing:
    - "Add checkfirst=True to enum creation in upgrade(): pipeline_state_enum.create(op.get_bind(), checkfirst=True)"
  debug_session: ""

- truth: "All 245 tests pass with zero failures or errors"
  status: failed
  reason: "User reported: 235 passed, 4 failed, 6 errors. All 10 failures are in tests/test_llm/test_service.py (Phase 1 LLM service) due to litellm circular import bug. All Phase 2 tests pass."
  severity: minor
  test: 2
  root_cause: "litellm==1.82.1 has an internal circular import: litellm.__init__ -> litellm/llms/huggingface/embedding/handler.py -> litellm.utils (before litellm finishes init). Triggered because service.py has top-level 'from litellm import acompletion' and llm/__init__.py eagerly imports LLMService."
  artifacts:
    - path: "src/hackeragent/llm/service.py"
      issue: "Top-level 'from litellm import acompletion' triggers circular import at module load time"
    - path: "src/hackeragent/llm/__init__.py"
      issue: "Eagerly imports LLMService, propagating the litellm import to any hackeragent.llm consumer"
    - path: "pyproject.toml"
      issue: "Pins litellm==1.82.1 which contains the circular import defect"
  missing:
    - "Update litellm to a version that fixes the circular import, OR defer the litellm import in service.py to inside method bodies"
  debug_session: ""
