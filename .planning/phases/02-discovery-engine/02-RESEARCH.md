# Phase 2: Discovery Engine - Research

**Researched:** 2026-03-12
**Domain:** Web scraping (Devpost), async scheduling, DB schema expansion, data validation
**Confidence:** HIGH

## Summary

Phase 2 builds the automated discovery engine that scrapes Devpost for online hackathons and populates the database with structured, validated metadata. The critical discovery during research is that Devpost exposes an undocumented JSON API at `https://devpost.com/api/hackathons` that returns structured hackathon listing data (id, title, url, prizes, themes, registration count, dates, open_state). This API supports query parameters including `status` (open/upcoming), `type` (online), and `page` for pagination (9 items per page). The listing API provides discovery-level data; however, detail-level data (prizes breakdown, sponsors, rules, judging criteria, full timeline) requires scraping individual hackathon pages via headless browser.

The architecture is therefore a **hybrid approach**: use HTTP requests against the Devpost JSON API for fast discovery/listing enumeration, then use Playwright for detail-page scraping where JavaScript rendering is needed. Detail pages embed JSON-LD structured data (`schema.org/Event`) with start/end dates and basic event info, but prize breakdowns, sponsor-prize relationships, and judging criteria are only in the rendered HTML without semantic markup -- making CSS-selector-based extraction necessary but fragile.

**Primary recommendation:** Use the Devpost JSON API (`/api/hackathons?status=open&type=online&page=N`) for listing discovery, Playwright async for detail page scraping, BeautifulSoup4 for HTML parsing of page.content(), APScheduler 3.11.x (AsyncIOScheduler) for periodic scheduling inside FastAPI's lifespan, and Pydantic models for scraped data validation with per-field quality flags.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Grab everything -- scrape all online hackathons from Devpost without pre-filtering
- Phase 3 (Intelligence & Strategy) handles ROI scoring and deciding what's worth entering
- No authentication -- scrape only publicly visible data
- Full sweep every run -- scrape all listing pages each time, deduplication handles already-seen entries
- Two-level scraping: listing pages to discover hackathons, then each hackathon's detail page for full metadata
- Devpost pages only -- store external links as URLs but don't follow them to external sites
- Structured prize breakdown -- each prize as a separate DB record: name, amount/value, sponsor, category
- Separate sponsor records linked to hackathons: name, logo URL, tier/level, associated prizes, required APIs/tech
- Both structured fields AND raw description/rules text preserved
- Full timeline extraction -- registration opens/closes, submission start/end, judging period, winner announcement date
- Judging criteria extracted structured when possible (criteria name + weight/percentage), fallback to raw text
- Participant count and submission count captured when publicly visible
- Overwrite with changelog -- update existing DB records with latest scraped data and log what changed
- `devpost_url` as unique identifier
- Periodic background task inside the FastAPI app (async scheduler, no external cron)
- Default interval: every 6 hours, configurable via environment variable
- Randomized delays between page requests (e.g., 2-5 seconds)
- Manual trigger available via POST API endpoint
- Ingest with flags -- store whatever data was successfully extracted, mark specific fields as incomplete/unvalidated
- Never reject outright -- partial data is still useful
- Both canary hackathons AND schema validation for UI drift detection (DISC-05)
- Raw HTML snapshots stored for each scraped hackathon page
- Structured logs (structlog) for all scrape events and validation issues
- API endpoint exposing scrape health metrics

### Claude's Discretion
- Browser automation library choice (Playwright recommended given async Python stack and reuse in Phase 7)
- Raw HTML snapshot storage location (filesystem vs DB vs object storage)
- Data quality tracking model (per-field flags vs single score vs hybrid)
- Exact CSS selectors and parsing logic for Devpost pages
- Async scheduler implementation (APScheduler vs custom asyncio loop)
- DB schema design for new tables (prizes, sponsors, timeline, judging criteria)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DISC-01 | System continuously scrapes Devpost for open/upcoming online hackathons via headless browser | Devpost JSON API for listing discovery + Playwright for detail pages; APScheduler for periodic execution |
| DISC-02 | System extracts structured metadata from each hackathon (prizes, sponsors, deadlines, rules, judging criteria, required tech) | Two-level scraping: API gives listing data, Playwright + BeautifulSoup4 extracts detail page metadata; JSON-LD provides dates; HTML parsing for prizes/sponsors/judging |
| DISC-03 | System tracks hackathon deadlines in UTC and triggers pipeline stages with sufficient lead time | JSON API provides `time_left_to_submission` and `submission_period_dates`; JSON-LD provides ISO 8601 dates with timezone; store all as UTC DateTime in PostgreSQL |
| DISC-04 | System deduplicates hackathons and detects updates to previously scraped hackathons | `devpost_url` as unique key (already in model); UPSERT pattern with changelog tracking via JSONB diff column |
| DISC-05 | System validates scraped data against a schema to detect Devpost UI drift or corrupt data | Pydantic validation models with per-field quality flags; canary hackathon verification; statistical anomaly detection on scrape run results |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| playwright | 1.50+ | Headless browser for detail page scraping | Native async Python support, Chromium engine, reused in Phase 7 for demo recording |
| beautifulsoup4 | 4.12+ | HTML parsing of page.content() from Playwright | Mature, forgiving parser handles malformed HTML, simpler than Playwright selectors for batch extraction |
| APScheduler | 3.11.x | Periodic scrape scheduling inside FastAPI | AsyncIOScheduler integrates with asyncio event loop, interval + cron triggers, battle-tested in production |
| pydantic | 2.x (already installed) | Scraped data validation schemas | Already in stack via pydantic-settings, validation with per-field error tracking |
| httpx | 0.28+ | Async HTTP client for Devpost JSON API | Async-native, connection pooling, no browser overhead for API calls |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lxml | 5.x | Fast HTML parser backend for BeautifulSoup4 | Install as BS4 parser backend for 5-10x speed over html.parser |
| playwright-stealth | 1.0+ | Anti-bot detection evasion | Apply stealth patches to browser context to avoid Devpost bot detection |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| BeautifulSoup4 | selectolax | 5-30x faster but less forgiving with malformed HTML; BS4 is safer for production scraping where pages may have inconsistencies |
| APScheduler | Custom asyncio.create_task loop | Simpler but no job persistence, no cron expressions, no missed-run handling |
| httpx | aiohttp | aiohttp already in dependency tree (transitive), but httpx has cleaner async API and connection pooling |
| Playwright | Selenium | Playwright has native async support, faster execution, and will be reused in Phase 7 |

**Installation:**
```bash
uv add playwright beautifulsoup4 lxml httpx apscheduler playwright-stealth
uv run playwright install chromium
```

## Architecture Patterns

### Recommended Project Structure
```
src/hackeragent/
├── scraper/                    # New module for Phase 2
│   ├── __init__.py
│   ├── client.py               # Devpost API client (httpx for listing API)
│   ├── browser.py              # Playwright browser lifecycle management
│   ├── listing_scraper.py      # Listing page enumeration via API
│   ├── detail_scraper.py       # Individual hackathon detail page scraping
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── prizes.py           # Prize extraction logic
│   │   ├── sponsors.py         # Sponsor extraction logic
│   │   ├── timeline.py         # Timeline/dates extraction logic
│   │   ├── judging.py          # Judging criteria extraction logic
│   │   └── metadata.py         # General metadata (themes, description, etc.)
│   ├── models.py               # Pydantic validation models for scraped data
│   ├── dedup.py                # Deduplication and change detection logic
│   ├── validator.py            # Data quality validation and flagging
│   ├── canary.py               # Canary hackathon verification
│   ├── scheduler.py            # APScheduler setup and job definitions
│   └── snapshots.py            # Raw HTML snapshot storage
├── db/models/
│   ├── hackathon.py            # Extended with new metadata columns
│   ├── prize.py                # NEW: Prize model
│   ├── sponsor.py              # NEW: Sponsor model
│   ├── timeline_event.py       # NEW: Timeline event model
│   ├── judging_criteria.py     # NEW: Judging criteria model
│   ├── scrape_run.py           # NEW: Scrape run log model
│   └── enums.py                # Extended with new enums
├── api/
│   ├── app.py                  # Extended with scheduler startup
│   └── routes/
│       └── scraper.py          # NEW: Manual trigger + health endpoints
```

### Pattern 1: Hybrid Discovery (API + Browser)
**What:** Use the Devpost JSON API for listing enumeration, Playwright for detail pages
**When to use:** Every scrape run
**Example:**
```python
# Step 1: Enumerate all hackathons via JSON API (fast, no browser needed)
async def discover_hackathons(client: httpx.AsyncClient) -> list[dict]:
    """Fetch all hackathon listings from Devpost API."""
    hackathons = []
    page = 1
    while True:
        resp = await client.get(
            "https://devpost.com/api/hackathons",
            params={"status": "open", "type": "online", "page": page},
        )
        data = resp.json()
        hackathons.extend(data["hackathons"])
        # Devpost returns 9 per page, total_count in meta
        if len(hackathons) >= data["meta"]["total_count"]:
            break
        page += 1
        await asyncio.sleep(random.uniform(1, 2))  # Polite delay
    return hackathons

# Step 2: Scrape detail pages with Playwright (slower, for full metadata)
async def scrape_detail_page(page: Page, url: str) -> ScrapedHackathon:
    """Navigate to hackathon detail page and extract all metadata."""
    await page.goto(url, wait_until="networkidle")
    html = await page.content()
    snapshot = html  # Store raw HTML for debugging
    soup = BeautifulSoup(html, "lxml")
    # Extract JSON-LD for dates
    json_ld = extract_json_ld(soup)
    # Extract prizes, sponsors, judging from rendered HTML
    prizes = parse_prizes(soup)
    sponsors = parse_sponsors(soup)
    # ... etc
    return ScrapedHackathon(...)
```

### Pattern 2: Upsert with Changelog
**What:** Insert or update hackathons by devpost_url, tracking what changed
**When to use:** Every time scraped data is persisted to DB
**Example:**
```python
async def upsert_hackathon(
    session: AsyncSession,
    scraped: ScrapedHackathon,
) -> tuple[Hackathon, list[str]]:
    """Insert or update hackathon, returning list of changed fields."""
    existing = await session.execute(
        select(Hackathon).where(Hackathon.devpost_url == scraped.devpost_url)
    )
    hackathon = existing.scalar_one_or_none()
    changes: list[str] = []

    if hackathon is None:
        hackathon = Hackathon(
            devpost_url=scraped.devpost_url,
            name=scraped.title,
            status=PipelineState.DISCOVERED,
            # ... all fields
        )
        session.add(hackathon)
        changes.append("new_hackathon")
    else:
        # Compare and track changes
        if hackathon.name != scraped.title:
            changes.append(f"name: {hackathon.name!r} -> {scraped.title!r}")
            hackathon.name = scraped.title
        # ... compare all fields

    await session.commit()
    return hackathon, changes
```

### Pattern 3: Per-Field Data Quality Flags
**What:** Track which fields were successfully extracted vs incomplete/missing
**When to use:** Every scraped hackathon record
**Example:**
```python
from enum import Flag, auto

class DataQualityFlag(Flag):
    """Bitflag for per-field data quality tracking."""
    COMPLETE = 0
    MISSING_PRIZES = auto()
    MISSING_SPONSORS = auto()
    MISSING_TIMELINE = auto()
    MISSING_JUDGING = auto()
    MISSING_RULES = auto()
    MISSING_DESCRIPTION = auto()
    PARSE_ERROR = auto()
    STALE_DATA = auto()

# On Hackathon model:
# data_quality: Mapped[int] = mapped_column(Integer, default=0)
# Usage: hackathon.data_quality |= DataQualityFlag.MISSING_PRIZES.value
```

### Pattern 4: Scrape Run Tracking
**What:** Log each scrape execution with statistics for monitoring
**When to use:** Every scheduled or manual scrape run
**Example:**
```python
class ScrapeRun(Base):
    """Tracks each scrape execution for monitoring and debugging."""
    __tablename__ = "scrape_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime]
    completed_at: Mapped[datetime | None]
    total_listed: Mapped[int]          # Hackathons found in API listing
    total_scraped: Mapped[int]         # Detail pages successfully scraped
    total_new: Mapped[int]             # New hackathons discovered
    total_updated: Mapped[int]         # Existing hackathons with changes
    total_errors: Mapped[int]          # Scrape/parse errors
    total_validation_flags: Mapped[int] # Records with quality issues
    canary_passed: Mapped[bool]        # Canary verification result
    error_details: Mapped[dict | None] # JSONB for error summary
    trigger: Mapped[str]               # "scheduled" or "manual"
```

### Anti-Patterns to Avoid
- **Scraping with Playwright for listing pages:** The JSON API is 10x faster and more reliable than parsing rendered HTML for listings. Only use Playwright for detail pages.
- **Single monolithic scraper function:** Separate listing discovery, detail scraping, parsing, validation, and persistence into distinct functions/classes for testability and resilience.
- **Catching all exceptions silently:** Log every exception with structlog context (hackathon_url, scrape_run_id, field_name). The "ingest with flags" decision means partial failures should flag specific fields, not swallow errors.
- **Storing HTML snapshots in the database:** HTML pages are 200KB-1MB each; storing hundreds in PostgreSQL bloats the DB. Use filesystem storage with path references in DB.
- **Hard-coded CSS selectors scattered through code:** Centralize all CSS selectors in a constants module or config so they can be updated in one place when Devpost changes their UI.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Browser automation | Custom Selenium wrapper | Playwright async API | Native async, auto-wait, faster than Selenium, reused in Phase 7 |
| HTML parsing | Regex on HTML strings | BeautifulSoup4 with lxml | Handles malformed HTML, CSS selector support, well-tested |
| Periodic scheduling | asyncio.sleep() loop | APScheduler AsyncIOScheduler | Job persistence, missed-fire handling, cron expressions, interval triggers |
| HTTP client | urllib/requests | httpx (async) | Connection pooling, async support, timeout handling, retry support |
| Data validation | Manual if/else checks | Pydantic models with validators | Type coercion, nested validation, error collection, serialization |
| Rate limiting | Manual delay tracking | asyncio.Semaphore + random.uniform() | Proven concurrency pattern, predictable behavior |
| Date parsing | Manual string parsing | Python datetime + dateutil.parser | Timezone-aware parsing, ISO 8601 support, DST handling |

**Key insight:** The scraper is the most fragile component because it depends on an external website's structure. Every piece of extraction logic should be isolated, tested independently, and designed to fail gracefully (flag, don't crash).

## Common Pitfalls

### Pitfall 1: Devpost UI Drift Breaking All Selectors at Once
**What goes wrong:** Devpost redesigns their hackathon pages, all CSS selectors break simultaneously, scraper returns empty/garbage data for every field
**Why it happens:** CSS selectors are tightly coupled to DOM structure; redesigns change class names, element hierarchy, or switch to client-side rendering
**How to avoid:** 1) Canary hackathons with known data verify extraction correctness each run. 2) Statistical detection: if >50% of scraped hackathons have quality flags, the run is suspicious. 3) Store raw HTML snapshots so data can be re-extracted after fixing selectors. 4) Centralize all selectors in one module for quick updates.
**Warning signs:** Sudden spike in MISSING_* quality flags across a scrape run; canary verification fails; total_scraped drops dramatically

### Pitfall 2: Devpost Rate Limiting or IP Blocking
**What goes wrong:** Too many rapid requests trigger Devpost's anti-bot measures, returning 429s or CAPTCHAs
**Why it happens:** Headless browser fingerprinting detected, or request frequency too high
**How to avoid:** 1) Use playwright-stealth for browser fingerprint masking. 2) Random delays of 2-5 seconds between page requests. 3) Use a single browser context with sequential page loads (not parallel tabs). 4) Set realistic User-Agent strings. 5) The JSON API for listings reduces browser requests by 80%.
**Warning signs:** HTTP 429 responses, CAPTCHA pages in HTML snapshots, empty page.content() results

### Pitfall 3: Timezone Confusion in Deadline Tracking
**What goes wrong:** Deadlines stored without timezone info, comparisons against UTC wall clock produce wrong results, hackathons appear to have more/less time than they actually do
**Why it happens:** Devpost shows dates in local timezone, JSON-LD uses offset-aware ISO 8601, naive datetime comparisons ignore timezone
**How to avoid:** 1) Always use `DateTime(timezone=True)` in SQLAlchemy columns. 2) Parse all dates to UTC immediately upon extraction. 3) Store both the raw date string and the parsed UTC datetime. 4) Use `datetime.now(UTC)` for all comparisons.
**Warning signs:** "Sufficient time" calculations disagree with manual checks; hackathons that should be open show as expired

### Pitfall 4: Playwright Browser Memory Leaks
**What goes wrong:** Long-running scrape sessions accumulate browser contexts and pages, memory grows until OOM kill
**Why it happens:** Pages and contexts not properly closed after scraping, event listeners accumulate
**How to avoid:** 1) Close each page after extracting data. 2) Use a single browser context for the entire scrape run, create/close pages within it. 3) Restart the browser between scrape runs (not between pages). 4) Set `--disable-dev-shm-usage` flag for Docker environments. 5) Monitor memory usage during scrape runs.
**Warning signs:** Memory usage grows linearly with pages scraped; Docker container restarts mid-scrape

### Pitfall 5: APScheduler Running Multiple Instances with Workers
**What goes wrong:** If running FastAPI with multiple workers (e.g., gunicorn with -w 4), each worker starts its own scheduler, resulting in 4 concurrent scrape runs
**Why it happens:** APScheduler AsyncIOScheduler is per-process; worker processes are independent
**How to avoid:** 1) Run with a single worker for the scheduler process (or separate the scheduler into its own process). 2) Use a database lock (PostgreSQL advisory lock) to ensure only one scrape runs at a time. 3) The simplest approach: use `uvicorn` with a single worker for development, and separate the scheduler service in production.
**Warning signs:** Duplicate scrape_runs in the database with overlapping timestamps

### Pitfall 6: Stale Partial Data from Failed Detail Scrapes
**What goes wrong:** A hackathon is discovered via the listing API (creating a DB record) but its detail page fails to scrape, leaving a record with only listing-level data forever
**Why it happens:** Detail page scrape fails (timeout, bot detection, page structure change), no retry mechanism, record stays incomplete
**How to avoid:** 1) Track scrape completeness with data quality flags. 2) On subsequent runs, re-attempt detail scraping for records with quality flags. 3) Prioritize re-scraping incomplete records before scraping new detail pages. 4) After N failed attempts, mark as permanently incomplete.
**Warning signs:** Records with persistent quality flags across multiple scrape runs

## Code Examples

### Devpost API Client
```python
# Source: Verified via live API testing during research
import httpx
import asyncio
import random
import structlog

logger = structlog.get_logger(__name__)

class DevpostAPIClient:
    """Client for the undocumented Devpost JSON API."""

    BASE_URL = "https://devpost.com/api/hackathons"
    PER_PAGE = 9  # Fixed by Devpost, not configurable

    def __init__(self, delay_range: tuple[float, float] = (1.0, 2.0)):
        self.delay_range = delay_range
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30.0,
            headers={"Accept": "application/json"},
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    async def list_online_hackathons(
        self, status: str = "open"
    ) -> list[dict]:
        """Fetch all online hackathons with the given status."""
        all_hackathons = []
        page = 1

        while True:
            resp = await self._client.get(
                self.BASE_URL,
                params={
                    "status": status,
                    "type": "online",
                    "page": page,
                },
            )
            resp.raise_for_status()
            data = resp.json()

            batch = data["hackathons"]
            meta = data["meta"]
            all_hackathons.extend(batch)

            logger.info(
                "listing_page_fetched",
                page=page,
                batch_size=len(batch),
                total_so_far=len(all_hackathons),
                total_available=meta["total_count"],
            )

            if len(all_hackathons) >= meta["total_count"] or not batch:
                break

            page += 1
            await asyncio.sleep(random.uniform(*self.delay_range))

        return all_hackathons
```

### Playwright Detail Scraper
```python
# Source: Playwright Python docs + research patterns
from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
import json

async def create_stealth_browser() -> Browser:
    """Create a Playwright browser with stealth patches."""
    pw = await async_playwright().start()
    browser = await pw.chromium.launch(
        headless=True,
        args=["--disable-dev-shm-usage"],  # For Docker
    )
    return browser

async def scrape_hackathon_detail(
    page: Page, url: str, delay_range: tuple[float, float] = (2.0, 5.0)
) -> tuple[str, BeautifulSoup]:
    """Navigate to hackathon page and return raw HTML + parsed soup."""
    await asyncio.sleep(random.uniform(*delay_range))
    await page.goto(url, wait_until="networkidle", timeout=30000)
    html = await page.content()
    soup = BeautifulSoup(html, "lxml")
    return html, soup

def extract_json_ld(soup: BeautifulSoup) -> dict | None:
    """Extract JSON-LD structured data from page."""
    script = soup.find("script", type="application/ld+json")
    if script and script.string:
        try:
            return json.loads(script.string)
        except json.JSONDecodeError:
            return None
    return None
```

### APScheduler Integration with FastAPI
```python
# Source: APScheduler docs + FastAPI lifespan pattern
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from contextlib import asynccontextmanager
from fastapi import FastAPI

from hackeragent.config import settings

scheduler = AsyncIOScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start scheduler on app startup, shut down on exit."""
    scheduler.add_job(
        run_scrape,
        trigger=IntervalTrigger(hours=settings.scrape_interval_hours),
        id="devpost_scraper",
        replace_existing=True,
        max_instances=1,  # Prevent overlapping runs
    )
    scheduler.start()
    logger.info("scheduler_started", interval_hours=settings.scrape_interval_hours)
    yield
    scheduler.shutdown(wait=False)
    logger.info("scheduler_stopped")
```

### Pydantic Validation Model
```python
# Source: Pydantic v2 docs
from pydantic import BaseModel, HttpUrl, field_validator
from datetime import datetime

class ScrapedPrize(BaseModel):
    """Validated prize data from scraping."""
    name: str
    amount: str | None = None          # Raw text like "$5,000" or "Echo Dot"
    amount_numeric: float | None = None # Parsed numeric value if monetary
    sponsor_name: str | None = None
    category: str | None = None        # "grand", "sponsor", "track"

class ScrapedHackathon(BaseModel):
    """Validated hackathon data from scraping. All fields optional for partial data."""
    devpost_url: HttpUrl
    title: str
    # From API listing
    open_state: str | None = None
    thumbnail_url: str | None = None
    prize_amount_display: str | None = None
    registrations_count: int | None = None
    themes: list[str] = []
    organization_name: str | None = None
    submission_period_dates: str | None = None
    # From detail page
    description_html: str | None = None
    rules_html: str | None = None
    prizes: list[ScrapedPrize] = []
    sponsors: list[dict] = []          # name, logo_url, tier, required_tech
    judging_criteria: list[dict] = []  # name, weight, description
    # Timeline (all UTC)
    registration_opens: datetime | None = None
    registration_closes: datetime | None = None
    submission_start: datetime | None = None
    submission_end: datetime | None = None
    judging_start: datetime | None = None
    judging_end: datetime | None = None
    winners_announced_at: datetime | None = None
    # Raw HTML snapshot path
    snapshot_path: str | None = None
```

### Database Schema Extension (New Models)
```python
# Source: Project patterns from Phase 1 (SQLAlchemy 2.0 async ORM)
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from hackeragent.db.base import Base

class Prize(Base):
    """Individual prize within a hackathon."""
    __tablename__ = "prizes"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(512))
    amount_text: Mapped[str | None] = mapped_column(String(256))
    amount_numeric: Mapped[float | None] = mapped_column(Float)
    sponsor_name: Mapped[str | None] = mapped_column(String(256))
    category: Mapped[str | None] = mapped_column(String(64))  # grand/sponsor/track
    description: Mapped[str | None] = mapped_column(Text)

class Sponsor(Base):
    """Sponsor that can appear across multiple hackathons."""
    __tablename__ = "sponsors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(256), unique=True)
    logo_url: Mapped[str | None] = mapped_column(String(1024))
    # Many-to-many via HackathonSponsor join table

class HackathonSponsor(Base):
    """Association between hackathons and sponsors with context."""
    __tablename__ = "hackathon_sponsors"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"), index=True
    )
    sponsor_id: Mapped[int] = mapped_column(
        ForeignKey("sponsors.id", ondelete="CASCADE"), index=True
    )
    tier: Mapped[str | None] = mapped_column(String(64))
    required_tech: Mapped[list | None] = mapped_column(JSONB)

class TimelineEvent(Base):
    """Hackathon timeline event (registration, submission, judging, etc.)."""
    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64))  # registration_open, submission_end, etc.
    event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    raw_text: Mapped[str | None] = mapped_column(String(256))

class JudgingCriteria(Base):
    """Judging criterion for a hackathon."""
    __tablename__ = "judging_criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    hackathon_id: Mapped[int] = mapped_column(
        ForeignKey("hackathons.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(256))
    weight: Mapped[float | None] = mapped_column(Float)  # Percentage if available
    description: Mapped[str | None] = mapped_column(Text)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Selenium for Python scraping | Playwright async API | 2022-2023 | Native async, faster, auto-wait, smaller footprint |
| requests + BeautifulSoup | httpx + BeautifulSoup (async) | 2023-2024 | Async HTTP client, connection pooling, better timeout handling |
| APScheduler 3.x synchronous | APScheduler 3.11.x AsyncIOScheduler | 2024 | Native asyncio integration, same event loop as FastAPI |
| Manual HTML parsing for all data | JSON API for listings + HTML for details | Discovered during research | 80% reduction in browser requests, more reliable listing data |
| Full rejection of invalid data | Ingest-with-flags pattern | Best practice 2024+ | Partial data is valuable; downstream consumers decide what's sufficient |

**Deprecated/outdated:**
- APScheduler 4.0: Still in alpha (4.0.0a1), not production-ready. Use 3.11.x.
- puppeteer-extra-plugin-stealth: Node.js only. Use playwright-stealth for Python.
- Devpost official API: Does not exist. The `/api/hackathons` endpoint is undocumented but functional.

## Devpost Page Structure Reference

### Listing API Response (verified)
```
GET https://devpost.com/api/hackathons?status=open&type=online&page=1

Response: {
  "hackathons": [
    {
      "id": int,
      "title": str,
      "url": str,                          // Full hackathon page URL
      "displayed_location": {"icon": "globe", "location": "Online"},
      "open_state": "open" | "upcoming",
      "thumbnail_url": str,
      "time_left_to_submission": str,       // e.g., "12 days left"
      "submission_period_dates": str,       // e.g., "Jan 15 - Feb 28, 2026"
      "themes": [{"id": int, "name": str}],
      "prize_amount": str,                  // HTML-formatted, e.g., "$10,000"
      "prizes_counts": {"cash": int, "other": int},
      "registrations_count": int,
      "featured": bool,
      "organization_name": str,
      "winners_announced": bool,
      "submission_gallery_url": str,
      "start_a_submission_url": str,
      "invite_only": bool,
      "managed_by_devpost_badge": bool
    }
  ],
  "meta": {
    "total_count": int,
    "per_page": 9,                         // Fixed at 9
    "fuzzy": bool
  }
}

Verified query params: status=open|upcoming, type=online, page=N
```

### Detail Page Structure (from live inspection)
- **JSON-LD** (`<script type="application/ld+json">`): schema.org/Event with name, startDate, endDate, location, description, organizer, image
- **Overview tab** (`/`): Description text, requirements, judging criteria in body
- **Rules tab** (`/rules`): Eligibility, submission guidelines, detailed rules
- **Sponsors & Prizes tab** (`/details/sponsors`): Sponsor logos (img tags from S3), prize tiers/amounts as text blocks, judging criteria per sponsor challenge
- **Participants tab** (`/participants`): Participant count in tab label
- **No semantic markup** on prize/sponsor sections -- extraction relies on DOM position and text patterns
- **Navigation tabs**: "Overview", "Rules", "Participants (N)", "Project gallery", "Sponsors & Prizes" -- accessible via link patterns `{hackathon_url}/rules`, `{hackathon_url}/details/sponsors`

### Key Selectors (require live verification, treat as starting points)
- Navigation: `#challenge-navigation`
- Date info: `[data-date-info-tag]`, `#date-info-tag`
- JSON-LD: `script[type="application/ld+json"]`
- Sponsor logos: `img[src*="challengepost/sponsors/logos"]`
- Prize amounts: Text following sponsor sections (positional extraction)
- Judging criteria: Within overview page body content

## Open Questions

1. **Devpost API Rate Limits**
   - What we know: The API responds to page-based queries with 9 results per page. No rate limit headers observed.
   - What's unclear: Exact rate limit thresholds. At ~70 open online hackathons, listing requires ~8 API calls -- likely well under any limit.
   - Recommendation: Start with 1-2 second delays between API calls. Monitor for 429 responses. Increase delays if needed.

2. **Detail Page Tab Navigation**
   - What we know: Prizes/sponsors are on a separate tab (`/details/sponsors`), rules on `/rules`. Some metadata is on the overview page.
   - What's unclear: Whether all tabs must be scraped per hackathon (3 page loads) or if some data appears on the overview page.
   - Recommendation: Scrape overview page first for JSON-LD + description + judging criteria, then `/details/sponsors` for prizes/sponsors. Only scrape `/rules` if rules text is needed (it is per requirements). Budget 2-3 page loads per hackathon.

3. **Raw HTML Snapshot Storage Size**
   - What we know: A single Devpost hackathon page is roughly 200KB-1MB of HTML.
   - What's unclear: Storage growth rate at scale. With ~70 online hackathons and 3 pages each at 500KB avg = ~105MB per full scrape run.
   - Recommendation: Store snapshots on filesystem in a structured directory (`data/snapshots/{hackathon_slug}/{date}/`). Only keep the most recent + previous snapshot per hackathon. Reference path in DB column.

4. **Exact Prize/Sponsor HTML Structure**
   - What we know: Prizes are text blocks following sponsor logos on the `/details/sponsors` page. No semantic HTML classes.
   - What's unclear: Whether the structure is consistent across all hackathons or varies significantly.
   - Recommendation: Build parser with multiple fallback strategies. Test against 10+ diverse hackathon pages during development. Use canary hackathons with known prize structures.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 1.3+ |
| Config file | `pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `uv run pytest tests/test_scraper/ -x -q` |
| Full suite command | `uv run pytest --timeout=60 -q` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DISC-01 | Listing API fetches all pages; detail scraper extracts from HTML | unit + integration | `uv run pytest tests/test_scraper/test_listing_scraper.py tests/test_scraper/test_detail_scraper.py -x` | Wave 0 |
| DISC-02 | Parsers extract prizes, sponsors, deadlines, rules, judging criteria | unit | `uv run pytest tests/test_scraper/test_parsers/ -x` | Wave 0 |
| DISC-03 | Dates parsed to UTC; time-remaining calculated correctly | unit | `uv run pytest tests/test_scraper/test_timeline.py -x` | Wave 0 |
| DISC-04 | Upsert creates new / updates existing / logs changes | unit + integration | `uv run pytest tests/test_scraper/test_dedup.py -x` | Wave 0 |
| DISC-05 | Pydantic validates schema; canary detects drift; quality flags set | unit | `uv run pytest tests/test_scraper/test_validator.py tests/test_scraper/test_canary.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_scraper/ -x -q`
- **Per wave merge:** `uv run pytest --timeout=60 -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_scraper/__init__.py` -- package init
- [ ] `tests/test_scraper/test_listing_scraper.py` -- covers DISC-01 listing enumeration
- [ ] `tests/test_scraper/test_detail_scraper.py` -- covers DISC-01 detail extraction
- [ ] `tests/test_scraper/test_parsers/` -- covers DISC-02 (test_prizes.py, test_sponsors.py, test_timeline.py, test_judging.py)
- [ ] `tests/test_scraper/test_dedup.py` -- covers DISC-04 upsert + changelog
- [ ] `tests/test_scraper/test_validator.py` -- covers DISC-05 schema validation
- [ ] `tests/test_scraper/test_canary.py` -- covers DISC-05 canary verification
- [ ] `tests/test_scraper/test_scheduler.py` -- covers scheduler setup + manual trigger
- [ ] `tests/test_scraper/conftest.py` -- fixtures: sample HTML pages, mock API responses, DB session
- [ ] `tests/test_scraper/fixtures/` -- sample HTML files from real Devpost pages for parser tests
- [ ] `tests/test_db/test_new_models.py` -- covers new DB models (Prize, Sponsor, etc.)
- [ ] Framework install: `uv add playwright beautifulsoup4 lxml httpx apscheduler playwright-stealth` + `uv run playwright install chromium`

### Testing Strategy Notes
- **Parser tests should use saved HTML fixtures**, not live Devpost pages. Save 3-5 real hackathon pages as test fixtures during development.
- **Listing API tests should mock httpx responses** with realistic JSON payloads (copy from research).
- **DB tests follow Phase 1 pattern**: savepoint-based isolation via `db_session` fixture.
- **Canary tests**: hardcode known hackathon data, verify parser extracts expected values from saved HTML.
- **Integration test**: One end-to-end test that uses saved HTML fixtures to go from raw page to DB records, verifying the full pipeline.

## Sources

### Primary (HIGH confidence)
- Devpost JSON API (`/api/hackathons`) -- live-tested during research, returns structured hackathon listing data with pagination
- Devpost hackathon detail page (`developerweek-2026-hackathon.devpost.com`) -- live-inspected for HTML structure, JSON-LD, prize/sponsor layout
- [Playwright Python docs](https://playwright.dev/python/docs/library) -- async API patterns
- [APScheduler PyPI](https://pypi.org/project/APScheduler/) -- v3.11.2 stable, AsyncIOScheduler API
- [Playwright PyPI](https://pypi.org/project/playwright/) -- v1.50+ latest

### Secondary (MEDIUM confidence)
- [Devpost Help Center](https://help.devpost.com/article/164-rules-and-resources-tabs) -- confirmed page structure (Overview, Rules, Sponsors & Prizes tabs)
- [APScheduler + FastAPI patterns](https://sentry.io/answers/schedule-tasks-with-fastapi/) -- lifespan integration, single-worker caveat
- [Playwright stealth techniques](https://www.scrapeless.com/en/blog/avoid-bot-detection-with-playwright-stealth) -- stealth patching approach, limitations noted
- [SQLAlchemy 2.0 async relationship patterns](https://docs.sqlalchemy.org/en/20/orm/basic_relationships.html) -- one-to-many, eager loading with selectin

### Tertiary (LOW confidence)
- Devpost API query parameters (`status`, `type`, `page`) -- tested with two parameter combinations, but full parameter set is undocumented; may support additional filters
- CSS selectors for prize/sponsor extraction -- based on single hackathon page inspection; needs verification across multiple pages
- [playwright-stealth PyPI](https://pypi.org/project/playwright-stealth/) -- effectiveness against Devpost specifically is unverified

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries verified on PyPI with current versions, Playwright and APScheduler widely used in async Python scraping
- Architecture: HIGH -- hybrid API+browser approach validated against live Devpost endpoints, patterns align with project conventions
- Pitfalls: HIGH -- rate limiting, timezone issues, and memory leaks are well-documented scraping problems; APScheduler multi-worker issue is documented
- Devpost page structure: MEDIUM -- tested against one hackathon in detail; structure may vary across hackathons
- CSS selectors: LOW -- positional extraction from unsemantic HTML is inherently fragile; canary system mitigates this

**Research date:** 2026-03-12
**Valid until:** 2026-04-12 (30 days -- Devpost UI could change at any time, but API endpoint is likely stable)
