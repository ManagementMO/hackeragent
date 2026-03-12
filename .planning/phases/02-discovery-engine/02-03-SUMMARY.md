---
phase: 02-discovery-engine
plan: 03
subsystem: scraper, api
tags: [sqlalchemy-upsert, changelog-jsonb, advisory-lock, apscheduler, fastapi-background-tasks, canary-verification, statistical-validation]

# Dependency graph
requires:
  - phase: 02-discovery-engine/01
    provides: "ORM models (Hackathon, Prize, Sponsor, etc.), Pydantic scraper models, DataQualityFlag"
  - phase: 02-discovery-engine/02
    provides: "DevpostAPIClient, BrowserManager, discover_hackathons, scrape_hackathon_tabs, parsers, save_snapshot"
  - phase: 01-foundation
    provides: "async DB engine/session, Settings config, FastAPI app skeleton"
provides:
  - "upsert_hackathon with field-level changelog in JSONB"
  - "upsert_related_records for prizes, sponsors, timeline, judging"
  - "Sponsor get-or-create for cross-hackathon dedup"
  - "validate_scrape_run for statistical anomaly detection"
  - "verify_canaries with 3 known hackathon definitions"
  - "run_scrape end-to-end orchestrator with advisory lock"
  - "APScheduler integration via setup_scheduler"
  - "POST /api/scraper/trigger for manual scrape"
  - "GET /api/scraper/health for status monitoring"
affects: [03-intelligence, 10-dashboard]

# Tech tracking
tech-stack:
  added: []
  patterns: [postgresql-advisory-lock, jsonb-changelog-tracking, background-task-pattern, canary-verification, statistical-validation]

key-files:
  created:
    - src/hackeragent/scraper/dedup.py
    - src/hackeragent/scraper/validator.py
    - src/hackeragent/scraper/canary.py
    - src/hackeragent/scraper/orchestrator.py
    - src/hackeragent/scraper/scheduler.py
    - src/hackeragent/api/routes/__init__.py
    - src/hackeragent/api/routes/scraper.py
    - tests/test_scraper/test_dedup.py
    - tests/test_scraper/test_validator.py
    - tests/test_scraper/test_canary.py
    - tests/test_scraper/test_orchestrator.py
    - tests/test_scraper/test_scheduler.py
  modified:
    - src/hackeragent/scraper/__init__.py
    - src/hackeragent/api/app.py

key-decisions:
  - "PostgreSQL advisory lock (pg_try_advisory_lock) for scrape concurrency control"
  - "Canary hackathons check structural correctness (title match, prizes exist) not exact content values"
  - "APScheduler runs as coroutine directly in asyncio loop (not wrapper)"
  - "POST /trigger uses FastAPI BackgroundTasks for fire-and-forget scrape execution"

patterns-established:
  - "Advisory lock pattern: try-lock on entry, release in finally block"
  - "Canary verification: define known-good data, check structural extraction after each run"
  - "Statistical validation: compare current run stats against rolling average of last 5 runs"
  - "JSONB changelog: append-only list of {timestamp, changes} entries for field-level audit"

requirements-completed: [DISC-01, DISC-04, DISC-05]

# Metrics
duration: 10min
completed: 2026-03-12
---

# Phase 2 Plan 03: Scrape Pipeline Summary

**End-to-end scrape orchestrator with upsert/changelog dedup, canary verification, statistical validation, APScheduler periodic runs, and FastAPI trigger/health endpoints**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-12T06:00:33Z
- **Completed:** 2026-03-12T06:10:52Z
- **Tasks:** 2
- **Files modified:** 14

## Accomplishments
- Dedup layer: upsert_hackathon with field-level changelog tracking in JSONB, sponsor get-or-create for cross-hackathon dedup
- Data quality: statistical anomaly detector (low counts, high errors, high flags) and canary system verifying 3 known hackathons
- Orchestrator: wires listing discovery -> detail scraping -> parsing -> persistence -> canary -> validation into a single run_scrape() call
- Concurrency: PostgreSQL advisory lock prevents concurrent scrape runs
- Scheduling: APScheduler configured in FastAPI lifespan, default 6-hour interval
- API: POST /api/scraper/trigger (202 + background task) and GET /api/scraper/health (last run stats + schedule info)
- 33 new tests (27 dedup/validator/canary + 6 orchestrator/scheduler), 236 total passing

## Task Commits

Each task was committed atomically:

1. **Task 1: Upsert with changelog, canary verification, and data quality validation** - `18cd6f9` (feat)
2. **Task 2: Scrape orchestrator, APScheduler integration, and FastAPI endpoints** - `86ed4ac` (feat)

_Both tasks followed TDD: RED (failing tests) -> GREEN (implementation) -> commit_

## Files Created/Modified
- `src/hackeragent/scraper/dedup.py` - upsert_hackathon with changelog, upsert_related_records, sponsor get-or-create
- `src/hackeragent/scraper/validator.py` - validate_scrape_run statistical anomaly detection
- `src/hackeragent/scraper/canary.py` - CANARY_HACKATHONS definitions, verify_canaries checker
- `src/hackeragent/scraper/orchestrator.py` - run_scrape end-to-end pipeline with advisory lock
- `src/hackeragent/scraper/scheduler.py` - setup_scheduler APScheduler config, get_next_run_time
- `src/hackeragent/api/routes/__init__.py` - Routes package init
- `src/hackeragent/api/routes/scraper.py` - POST /trigger and GET /health endpoints
- `src/hackeragent/api/app.py` - Added scraper router inclusion and scheduler lifespan
- `src/hackeragent/scraper/__init__.py` - Extended with all new exports
- `tests/test_scraper/test_dedup.py` - 16 tests for upsert and related records
- `tests/test_scraper/test_validator.py` - 6 tests for statistical validation
- `tests/test_scraper/test_canary.py` - 7 tests for canary verification
- `tests/test_scraper/test_orchestrator.py` - 3 tests for orchestrator pipeline
- `tests/test_scraper/test_scheduler.py` - 3 tests for scheduler and API endpoints

## Decisions Made
- **PostgreSQL advisory lock:** Used pg_try_advisory_lock with a fixed lock ID to prevent concurrent scrape runs at the database level (in addition to APScheduler max_instances=1)
- **Canary structural checks only:** Canary hackathons verify title matches and prize existence rather than exact values, since real Devpost content changes over time
- **APScheduler coroutine job:** run_scrape registered directly as an async job rather than using a sync wrapper, since AsyncIOScheduler natively supports coroutines
- **Fire-and-forget trigger:** POST /trigger uses FastAPI BackgroundTasks to return 202 immediately while the scrape runs asynchronously

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Pydantic HttpUrl adds trailing slash to URLs (e.g., "https://example.com" becomes "https://example.com/"). Test assertion adjusted to match. Not a code issue -- just a test expectation correction.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Complete discovery engine ready: API discovery -> detail scraping -> parsing -> persistence -> quality validation
- Scrape pipeline runs on configurable schedule (default 6h) or manual trigger
- Health monitoring endpoint available for Phase 10 dashboard integration
- Phase 2 complete -- all 3 plans delivered. Phase 3 (Intelligence) can begin immediately.

---
*Phase: 02-discovery-engine*
*Completed: 2026-03-12*
