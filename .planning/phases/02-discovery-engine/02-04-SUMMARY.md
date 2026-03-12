---
phase: 02-discovery-engine
plan: 04
subsystem: scraper
tags: [orchestrator, timeline, deadline, json-ld, pipeline-eligibility]

# Dependency graph
requires:
  - phase: 02-discovery-engine
    provides: "Timeline parser with json_ld parameter, TimelineEvent model, orchestrator pipeline"
provides:
  - "Fixed parse_timeline call in orchestrator (no more TypeError)"
  - "has_sufficient_lead_time() for hackathon pipeline eligibility filtering"
  - "get_submission_deadline() for querying submission_end from TimelineEvent"
  - "Configurable min_pipeline_lead_time_hours setting"
affects: [03-intelligence, pipeline-eligibility]

# Tech tracking
tech-stack:
  added: []
  patterns: ["deadline evaluation via TimelineEvent query", "json_ld threading through parse pipeline"]

key-files:
  created:
    - src/hackeragent/scraper/deadline.py
    - tests/test_scraper/test_deadline.py
  modified:
    - src/hackeragent/scraper/orchestrator.py
    - src/hackeragent/config.py
    - src/hackeragent/scraper/__init__.py
    - tests/test_scraper/test_orchestrator.py

key-decisions:
  - "Thread json_ld through orchestrator rather than adding default parameter to parse_timeline"
  - "Return False (not eligible) when no submission_end event exists, treating unknown as ineligible"

patterns-established:
  - "Deadline evaluation pattern: query TimelineEvent for submission_end, compare against configurable threshold"

requirements-completed: [DISC-03, DISC-01]

# Metrics
duration: 7min
completed: 2026-03-12
---

# Phase 2 Plan 4: Gap Closure Summary

**Fixed parse_timeline TypeError via json_ld threading and implemented has_sufficient_lead_time deadline evaluation for pipeline eligibility**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-12T17:57:46Z
- **Completed:** 2026-03-12T18:04:22Z
- **Tasks:** 2
- **Files modified:** 6

## Accomplishments
- Fixed BLOCKER: orchestrator now calls extract_json_ld(overview_soup) before parse_timeline(overview_soup, json_ld), eliminating TypeError on every hackathon
- Implemented has_sufficient_lead_time() and get_submission_deadline() for Phase 3 hackathon eligibility filtering
- Added min_pipeline_lead_time_hours=48 configurable setting to Settings
- Exported deadline functions from scraper package
- All 245 project tests pass with zero regressions

## Task Commits

Each task was committed atomically using TDD (red-green):

1. **Task 1: Fix parse_timeline call-signature bug** - `3ca7c81` (test), `81c171a` (feat)
2. **Task 2: Implement has_sufficient_lead_time** - `79d9db4` (test), `6ca653d` (feat)

_TDD tasks each have 2 commits (RED test + GREEN implementation)_

## Files Created/Modified
- `src/hackeragent/scraper/deadline.py` - Lead-time evaluation functions (get_submission_deadline, has_sufficient_lead_time)
- `src/hackeragent/scraper/orchestrator.py` - Added extract_json_ld import and json_ld threading to parse_timeline call
- `src/hackeragent/config.py` - Added min_pipeline_lead_time_hours=48 setting
- `src/hackeragent/scraper/__init__.py` - Exported deadline functions
- `tests/test_scraper/test_deadline.py` - 6 tests for deadline evaluation (162 lines)
- `tests/test_scraper/test_orchestrator.py` - 3 new tests for json_ld threading, extract_json_ld mocks added to existing tests (597 lines)

## Decisions Made
- Thread json_ld through orchestrator pipeline (recommended fix from VERIFICATION.md) rather than adding a default parameter to parse_timeline -- preserves the explicit two-argument contract
- Return False when no submission_end event exists, treating unknown deadlines as ineligible for safety

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Orchestrator can now process hackathons without TypeError in real scrape runs
- Phase 3 (Intelligence) can consume has_sufficient_lead_time() for hackathon eligibility filtering
- min_pipeline_lead_time_hours is configurable via HACKERAGENT_MIN_PIPELINE_LEAD_TIME_HOURS env var
- Both DISC-01 and DISC-03 requirements satisfied

---
*Phase: 02-discovery-engine*
*Completed: 2026-03-12*
