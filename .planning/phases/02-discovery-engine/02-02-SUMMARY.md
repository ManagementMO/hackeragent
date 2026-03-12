---
phase: 02-discovery-engine
plan: 02
subsystem: scraper
tags: [httpx, playwright, beautifulsoup4, lxml, structlog, python-dateutil, html-parsing, json-ld]

# Dependency graph
requires:
  - phase: 02-discovery-engine/01
    provides: "Pydantic scraper models (ScrapedHackathon, ScrapedPrize, etc.), DevpostSelectors, DataQualityFlag"
  - phase: 01-foundation
    provides: "Settings config (snapshot_dir, scrape_interval_hours), structlog setup"
provides:
  - "DevpostAPIClient for paginated Devpost JSON API enumeration"
  - "BrowserManager for Playwright Chromium lifecycle with stealth patches"
  - "discover_hackathons for merged open+upcoming listing with URL dedup"
  - "scrape_detail_page and scrape_hackathon_tabs for detail page HTML capture"
  - "5 HTML parsers: prizes, sponsors, timeline, judging, metadata"
  - "save_snapshot/load_snapshot for filesystem HTML storage"
  - "extract_json_ld for JSON-LD structured data extraction"
affects: [02-03 (orchestrator), 03-intelligence]

# Tech tracking
tech-stack:
  added: [python-dateutil]
  patterns: [async-context-manager-client, html-fixture-testing, selector-centralization, graceful-parser-failure, json-ld-extraction]

key-files:
  created:
    - src/hackeragent/scraper/client.py
    - src/hackeragent/scraper/browser.py
    - src/hackeragent/scraper/listing_scraper.py
    - src/hackeragent/scraper/detail_scraper.py
    - src/hackeragent/scraper/snapshots.py
    - src/hackeragent/scraper/parsers/__init__.py
    - src/hackeragent/scraper/parsers/prizes.py
    - src/hackeragent/scraper/parsers/sponsors.py
    - src/hackeragent/scraper/parsers/timeline.py
    - src/hackeragent/scraper/parsers/judging.py
    - src/hackeragent/scraper/parsers/metadata.py
    - tests/test_scraper/fixtures/listing_response.json
    - tests/test_scraper/fixtures/detail_overview.html
    - tests/test_scraper/fixtures/detail_sponsors_prizes.html
    - tests/test_scraper/fixtures/detail_rules.html
    - tests/test_scraper/test_listing_scraper.py
    - tests/test_scraper/test_detail_scraper.py
    - tests/test_scraper/test_parsers/test_prizes.py
    - tests/test_scraper/test_parsers/test_sponsors.py
    - tests/test_scraper/test_parsers/test_timeline.py
    - tests/test_scraper/test_parsers/test_judging.py
    - tests/test_scraper/test_parsers/test_metadata.py
    - tests/test_scraper/test_timeline.py
  modified:
    - src/hackeragent/scraper/__init__.py
    - pyproject.toml
    - uv.lock

key-decisions:
  - "python-dateutil for flexible date parsing (dateutil.parser.isoparse and fuzzy parse)"
  - "All parsers centralize CSS selectors via DevpostSelectors frozen dataclass"
  - "Parsers return empty lists on missing sections rather than raising exceptions"
  - "JSON-LD dates as primary source, HTML date sections as supplementary"

patterns-established:
  - "Async context manager pattern for external service clients (DevpostAPIClient, BrowserManager)"
  - "HTML fixture files for deterministic parser testing without network calls"
  - "Per-field try/except in parsers with structlog warnings (never crash the scraper)"
  - "Selector centralization: all CSS queries use DevpostSelectors constants"
  - "Graceful fallback: structured extraction first, unstructured prose as fallback (judging criteria)"

requirements-completed: [DISC-01, DISC-02, DISC-03]

# Metrics
duration: 10min
completed: 2026-03-12
---

# Phase 2 Plan 02: Scraper Core Summary

**Devpost API client with pagination, Playwright browser manager, detail page scrapers, 5 HTML parsers (prizes/sponsors/timeline/judging/metadata), and snapshot storage -- all tested with 63 new tests using saved HTML fixtures**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-12T05:46:38Z
- **Completed:** 2026-03-12T05:56:51Z
- **Tasks:** 2
- **Files modified:** 29

## Accomplishments
- DevpostAPIClient: async httpx client with pagination for the undocumented Devpost JSON API, polite random delays, proper error handling
- BrowserManager: Playwright Chromium lifecycle as async context manager with playwright-stealth patches and --disable-dev-shm-usage for Docker
- Listing scraper (discover_hackathons): merges "open" and "upcoming" results with URL deduplication
- Detail scraper: scrape_detail_page returns (html, soup) tuple; scrape_hackathon_tabs navigates overview/rules/sponsors tabs
- 5 HTML parsers all using DevpostSelectors constants, with per-field error handling and structlog warnings
- Snapshot storage: save/load round-trip with date-stamped filesystem paths
- 63 new tests (18 listing/detail + 45 parser) all using mocked httpx and saved HTML fixtures -- zero live network calls
- 203 total tests passing (96 scraper + 107 existing)

## Task Commits

Each task was committed atomically:

1. **Task 1: Devpost API client, browser manager, listing/detail scrapers, snapshot storage** - `463cb69` (feat)
2. **Task 2: HTML parsers for prizes, sponsors, timeline, judging, metadata** - `fa0e400` (feat)

_Both tasks followed TDD: RED (failing tests) -> GREEN (implementation) -> commit_

## Files Created/Modified
- `src/hackeragent/scraper/client.py` - DevpostAPIClient async context manager with pagination
- `src/hackeragent/scraper/browser.py` - BrowserManager Playwright lifecycle with stealth
- `src/hackeragent/scraper/listing_scraper.py` - discover_hackathons with open+upcoming merge
- `src/hackeragent/scraper/detail_scraper.py` - scrape_detail_page and scrape_hackathon_tabs
- `src/hackeragent/scraper/snapshots.py` - save_snapshot and load_snapshot filesystem storage
- `src/hackeragent/scraper/parsers/__init__.py` - Re-exports all parse functions
- `src/hackeragent/scraper/parsers/prizes.py` - parse_prizes with dollar amount parsing
- `src/hackeragent/scraper/parsers/sponsors.py` - parse_sponsors with tier and logo extraction
- `src/hackeragent/scraper/parsers/timeline.py` - parse_timeline with JSON-LD + HTML dates, UTC conversion
- `src/hackeragent/scraper/parsers/judging.py` - parse_judging_criteria with prose fallback
- `src/hackeragent/scraper/parsers/metadata.py` - extract_json_ld, parse_metadata with description/rules/themes/counts
- `src/hackeragent/scraper/__init__.py` - Extended with all new exports
- `pyproject.toml` - Added python-dateutil dependency
- `tests/test_scraper/fixtures/` - 4 fixture files (JSON + 3 HTML)
- `tests/test_scraper/test_listing_scraper.py` - 10 tests for API client and listing scraper
- `tests/test_scraper/test_detail_scraper.py` - 8 tests for detail scraper and snapshots
- `tests/test_scraper/test_parsers/` - 42 tests across 5 parser test files
- `tests/test_scraper/test_timeline.py` - 3 integration tests for timeline parsing

## Decisions Made
- **python-dateutil for date parsing:** dateutil.parser.isoparse handles ISO 8601 with timezone offsets; fuzzy parsing handles free-form date strings from HTML. More robust than manual parsing.
- **All parsers use DevpostSelectors:** Zero hardcoded CSS strings in parser code. All queries go through the frozen dataclass, enabling single-point-of-change when Devpost updates their UI.
- **Parsers return empty lists, never exceptions:** Per the "ingest with flags" philosophy, missing sections are normal (not errors). Each parser wraps per-field extraction in try/except and logs warnings.
- **JSON-LD as primary date source:** JSON-LD provides structured ISO 8601 dates with timezone offsets. HTML dates are supplementary and parsed with fuzzy matching.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Added python-dateutil dependency**
- **Found during:** Task 2 (timeline parser implementation)
- **Issue:** python-dateutil not in project dependencies; needed for dateutil.parser.isoparse
- **Fix:** Ran `uv add python-dateutil` to add dependency
- **Files modified:** pyproject.toml, uv.lock
- **Verification:** `uv run python -c "from dateutil import parser"` succeeds
- **Committed in:** fa0e400 (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Necessary dependency for flexible date parsing. No scope creep.

## Issues Encountered
- test_timeline.py re-export approach using star import failed because conftest fixtures from test_parsers/ directory weren't available. Resolved by making test_timeline.py a standalone file with its own fixtures.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- All scraper core components ready for orchestration (Plan 02-03)
- Listing scraper can discover hackathons via API
- Detail scraper can navigate tabs and capture HTML
- All 5 parsers can extract structured data from HTML
- Snapshot storage provides debugging and re-parsing capability
- Plan 02-03 (scraper orchestrator, scheduler, dedup) can begin immediately

## Self-Check: PASSED

- All 23 claimed files verified present on disk
- Both task commits verified in git history (463cb69, fa0e400)
- 203 total tests passing (full suite)
- All verification commands succeed

---
*Phase: 02-discovery-engine*
*Completed: 2026-03-12*
