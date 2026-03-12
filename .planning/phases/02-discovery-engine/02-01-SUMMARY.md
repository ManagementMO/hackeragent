---
phase: 02-discovery-engine
plan: 01
subsystem: database, scraper
tags: [pydantic, sqlalchemy, playwright, beautifulsoup4, alembic, intflag, jsonb]

# Dependency graph
requires:
  - phase: 01-foundation
    provides: "Base ORM class, Hackathon model, PipelineState enum, async DB engine, Alembic config"
provides:
  - "Pydantic validation models for all scraped data (ScrapedHackathon, ScrapedPrize, etc.)"
  - "DataQualityFlag IntFlag enum for per-field quality tracking"
  - "Prize, Sponsor, HackathonSponsor, TimelineEvent, JudgingCriteria, ScrapeRun ORM models"
  - "Extended Hackathon model with metadata columns and relationships"
  - "DevpostSelectors centralized CSS selector config"
  - "Scraper package skeleton (hackeragent.scraper)"
affects: [02-02 (scraper implementation), 02-03 (orchestrator), 03-intelligence]

# Tech tracking
tech-stack:
  added: [playwright, beautifulsoup4, lxml, httpx, apscheduler, playwright-stealth]
  patterns: [pydantic-validation-models, intflag-bitflags, jsonb-changelog, m2m-join-table, cascade-delete-orphan]

key-files:
  created:
    - src/hackeragent/scraper/__init__.py
    - src/hackeragent/scraper/models.py
    - src/hackeragent/scraper/selectors.py
    - src/hackeragent/db/models/prize.py
    - src/hackeragent/db/models/sponsor.py
    - src/hackeragent/db/models/timeline_event.py
    - src/hackeragent/db/models/judging_criteria.py
    - src/hackeragent/db/models/scrape_run.py
    - alembic/versions/78f73d70f934_add_discovery_engine_models.py
    - tests/test_scraper/test_models.py
    - tests/test_scraper/conftest.py
    - tests/test_db/test_new_models.py
  modified:
    - pyproject.toml
    - uv.lock
    - src/hackeragent/db/models/enums.py
    - src/hackeragent/db/models/hackathon.py
    - src/hackeragent/db/models/__init__.py
    - src/hackeragent/config.py

key-decisions:
  - "DataQualityFlag as IntFlag (not Flag) for integer column storage compatibility"
  - "HackathonSponsor M2M join table with unique constraint rather than direct FK on Sponsor"
  - "JSONB for themes and changelog columns for flexible schema evolution"
  - "Manual Alembic migration instead of autogenerate (test conftest creates schema before autogenerate can detect diff)"

patterns-established:
  - "Pydantic validation models as data contracts between scraper and DB layer"
  - "IntFlag bitflags for data quality tracking stored as integer column"
  - "Centralized CSS selectors in frozen dataclass for single-point-of-change"
  - "JSONB columns for semi-structured data (themes, changelog, required_tech)"

requirements-completed: [DISC-02, DISC-03, DISC-04, DISC-05]

# Metrics
duration: 11min
completed: 2026-03-12
---

# Phase 2 Plan 01: Models & Schema Summary

**Pydantic scraper validation models with IntFlag quality tracking, 6 new ORM models, and Alembic migration for discovery engine data layer**

## Performance

- **Duration:** 11 min
- **Started:** 2026-03-12T05:32:18Z
- **Completed:** 2026-03-12T05:43:40Z
- **Tasks:** 2
- **Files modified:** 18

## Accomplishments
- Pydantic validation models for all scraped data types with field-level constraints (HttpUrl, timezone enforcement, weight range 0-100)
- DataQualityFlag IntFlag enum with 8 per-section bitflags for tracking data completeness
- 6 new ORM models (Prize, Sponsor, HackathonSponsor, TimelineEvent, JudgingCriteria, ScrapeRun) with proper FK relationships and cascade deletes
- Hackathon model extended with 13 new columns including JSONB for themes/changelog
- Clean Alembic migration with upgrade/downgrade round-trip verified
- 50 new tests (33 scraper model + 17 DB model) all passing alongside 43 existing tests

## Task Commits

Each task was committed atomically:

1. **Task 1: Pydantic models, DataQualityFlag, scraper skeleton** - `0965c49` (feat)
2. **Task 2: ORM models, Hackathon extension, Alembic migration** - `85bbe0c` (feat)

_Both tasks followed TDD: RED (failing tests) -> GREEN (implementation) -> commit_

## Files Created/Modified
- `src/hackeragent/scraper/models.py` - Pydantic validation models (ScrapedHackathon, ScrapedPrize, etc.)
- `src/hackeragent/scraper/selectors.py` - DevpostSelectors frozen dataclass with centralized CSS selectors
- `src/hackeragent/scraper/__init__.py` - Package init with re-exports
- `src/hackeragent/db/models/prize.py` - Prize ORM model with FK to hackathons
- `src/hackeragent/db/models/sponsor.py` - Sponsor + HackathonSponsor M2M models
- `src/hackeragent/db/models/timeline_event.py` - TimelineEvent with tz-aware DateTime
- `src/hackeragent/db/models/judging_criteria.py` - JudgingCriteria with nullable weight
- `src/hackeragent/db/models/scrape_run.py` - ScrapeRun for tracking scrape execution stats
- `src/hackeragent/db/models/enums.py` - Added DataQualityFlag IntFlag enum
- `src/hackeragent/db/models/hackathon.py` - Extended with 13 metadata columns + 4 relationships
- `src/hackeragent/db/models/__init__.py` - Re-exports all new models
- `src/hackeragent/config.py` - Added scrape_interval_hours and snapshot_dir settings
- `alembic/versions/78f73d70f934_add_discovery_engine_models.py` - Migration for all new tables/columns
- `tests/test_scraper/test_models.py` - 33 tests for Pydantic models and DataQualityFlag
- `tests/test_scraper/conftest.py` - Fixtures for complete/partial/minimal hackathon data
- `tests/test_db/test_new_models.py` - 17 tests for ORM models, relationships, constraints

## Decisions Made
- **DataQualityFlag as IntFlag:** Chose IntFlag over Flag for clean integer storage in PostgreSQL without type conversion issues
- **Manual Alembic migration:** Test conftest's `create_all` creates tables before autogenerate runs, producing empty migration. Wrote migration manually with proper naming convention constraints.
- **JSONB for themes/changelog/required_tech:** Flexible schema allows evolution without migrations for semi-structured data
- **HackathonSponsor join table:** Separate from Sponsor to allow cross-hackathon sponsor deduplication (INTL-03 requirement)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Alembic autogenerate produced empty migration because test conftest creates schema via `Base.metadata.create_all` before autogenerate can detect differences. Resolved by manually writing the migration with all operations.
- Alembic `upgrade head` initially failed with "type pipeline_state already exists" because the DB had been set up by tests without Alembic tracking. Resolved by stamping the initial revision before generating the new migration.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Data contracts (Pydantic models) ready for scraper implementation (Plan 02-02)
- Database schema fully migrated for storing scraped hackathon data
- CSS selectors centralized for detail page parsing
- All Phase 2 dependencies installed (playwright, bs4, httpx, apscheduler)
- Plan 02-02 (scraper implementation) can begin immediately

---
*Phase: 02-discovery-engine*
*Completed: 2026-03-12*
