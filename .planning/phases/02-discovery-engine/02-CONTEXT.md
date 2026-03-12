# Phase 2: Discovery Engine - Context

**Gathered:** 2026-03-12
**Status:** Ready for planning

<domain>
## Phase Boundary

Devpost scraping, metadata extraction, deduplication, and schema validation. The system continuously discovers online hackathons from Devpost, extracts structured metadata (prizes, sponsors, deadlines, rules, judging criteria), deduplicates entries, detects updates, and validates data quality. No analysis, scoring, or strategic decisions — those are Phase 3.

</domain>

<decisions>
## Implementation Decisions

### Hackathon Filtering
- Grab everything — scrape all online hackathons from Devpost without pre-filtering
- Phase 3 (Intelligence & Strategy) handles ROI scoring and deciding what's worth entering
- No authentication — scrape only publicly visible data
- Full sweep every run — scrape all listing pages each time, deduplication handles already-seen entries

### Scrape Depth
- Two-level scraping: listing pages to discover hackathons, then each hackathon's detail page for full metadata
- Devpost pages only — store external links as URLs but don't follow them to external sites

### Metadata Depth
- Structured prize breakdown — each prize as a separate DB record: name, amount/value, sponsor, category (grand vs sponsor vs track prize)
- Separate sponsor records linked to hackathons: name, logo URL, tier/level, associated prizes, required APIs/tech. Enables cross-hackathon sponsor mapping (INTL-03)
- Both structured fields AND raw description/rules text — structured extraction for discrete fields, raw text preserved for Phase 3's LLM analysis
- Full timeline extraction — registration opens/closes, submission start/end, judging period, winner announcement date (not just submission deadline)
- Judging criteria extracted structured when possible (criteria name + weight/percentage), fallback to raw text when unstructured
- Participant count and submission count captured when publicly visible

### Deduplication & Updates
- Overwrite with changelog — update existing DB records with latest scraped data and log what specifically changed (deadline moved, prize updated, etc.)
- `devpost_url` as unique identifier (already in Hackathon model)

### Scrape Scheduling
- Periodic background task inside the FastAPI app (async scheduler, no external cron)
- Default interval: every 6 hours, configurable via environment variable
- Randomized delays between page requests (e.g., 2-5 seconds) to avoid rate limiting/bot detection
- Manual trigger available via POST API endpoint for on-demand scraping runs

### Validation & Data Quality
- Ingest with flags — store whatever data was successfully extracted, mark specific fields as incomplete/unvalidated via a data quality tracking field
- Never reject outright — partial data is still useful for downstream phases
- Both canary hackathons AND schema validation for UI drift detection (DISC-05):
  - Canary: maintain known hackathons with known data, verify extraction correctness each run
  - Schema: flag when a scrape run returns significantly fewer results or many incomplete records
- Raw HTML snapshots stored for each scraped hackathon page — for debugging extraction failures and re-parsing after selector fixes

### Alerting & Monitoring
- Structured logs (structlog, consistent with Phase 1 patterns) for all scrape events and validation issues
- API endpoint exposing scrape health metrics (last run stats, error counts, validation flags)
- Phase 10 dashboard will consume these endpoints — no direct notification system in this phase

### Claude's Discretion
- Browser automation library choice (Playwright likely given async Python stack and reuse in Phase 7 demo recording)
- Whether to follow external links from Devpost pages (likely Devpost-only to keep scope bounded)
- Raw HTML snapshot storage location (filesystem vs DB vs object storage)
- Data quality tracking model (per-field flags vs single score vs hybrid)
- Exact CSS selectors and parsing logic for Devpost pages
- Async scheduler implementation (APScheduler vs custom asyncio loop)
- DB schema design for new tables (prizes, sponsors, timeline, judging criteria)

</decisions>

<specifics>
## Specific Ideas

- "Grab everything" philosophy — the scraper's job is exhaustive collection, Phase 3 does the filtering/scoring
- Prize structure must support Phase 3's sponsor-prize targeting strategy (INTL-06) — need granular prize-to-sponsor mapping
- Sponsor records must be query-able across hackathons for recurring sponsor detection (INTL-03)
- Raw text preservation matters — Phase 3 will use LLM to extract nuances from rules/descriptions that structured extraction misses
- Canary hackathons are a specific regression test: pick 3-5 known hackathons with known data, verify the scraper still gets correct results
- HTML snapshots are a debugging safety net — when selectors break, you can re-parse from stored HTML without re-scraping

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `Hackathon` model (`db/models/hackathon.py`): has `devpost_url` (unique), `name`, `status` — needs expansion with metadata fields or related tables
- `PipelineState` enum (`db/models/enums.py`): DISCOVERED is the entry state the scraper creates entries in
- `_persist_transition()` helper (`pipeline/nodes.py`): pattern for safe DB writes that never raise
- `async_session_factory` (`db/engine.py`): async session creation for DB operations
- `structlog` already configured for structured logging
- FastAPI app skeleton exists (`api/`) — scheduler and trigger endpoint integrate here
- Docker Compose already runs PostgreSQL + Redis

### Established Patterns
- SQLAlchemy 2.0 async ORM with `Mapped` type annotations
- Alembic for all schema changes
- Async-first throughout (asyncpg, async sessions)
- Environment variables for configuration (12-factor style)

### Integration Points
- New scraper module creates `Hackathon` records with status `DISCOVERED`
- New DB tables needed: prizes, sponsors, timeline events, judging criteria (related to hackathons)
- FastAPI app: add scheduler startup + manual trigger endpoint
- `analyze_node` (currently a stub) will eventually consume the data this phase produces

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-discovery-engine*
*Context gathered: 2026-03-12*
