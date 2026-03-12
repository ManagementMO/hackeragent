---
phase: 2
slug: discovery-engine
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-12
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x + pytest-asyncio 1.3+ |
| **Config file** | `pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `uv run pytest tests/test_scraper/ -x -q` |
| **Full suite command** | `uv run pytest --timeout=60 -q` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/test_scraper/ -x -q`
- **After every plan wave:** Run `uv run pytest --timeout=60 -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | DISC-01 | unit + integration | `uv run pytest tests/test_scraper/test_listing_scraper.py tests/test_scraper/test_detail_scraper.py -x` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 1 | DISC-02 | unit | `uv run pytest tests/test_scraper/test_parsers/ -x` | ❌ W0 | ⬜ pending |
| 02-01-03 | 01 | 1 | DISC-03 | unit | `uv run pytest tests/test_scraper/test_timeline.py -x` | ❌ W0 | ⬜ pending |
| 02-01-04 | 01 | 1 | DISC-04 | unit + integration | `uv run pytest tests/test_scraper/test_dedup.py -x` | ❌ W0 | ⬜ pending |
| 02-01-05 | 01 | 1 | DISC-05 | unit | `uv run pytest tests/test_scraper/test_validator.py tests/test_scraper/test_canary.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_scraper/__init__.py` — package init
- [ ] `tests/test_scraper/test_listing_scraper.py` — covers DISC-01 listing enumeration
- [ ] `tests/test_scraper/test_detail_scraper.py` — covers DISC-01 detail extraction
- [ ] `tests/test_scraper/test_parsers/` — covers DISC-02 (test_prizes.py, test_sponsors.py, test_timeline.py, test_judging.py)
- [ ] `tests/test_scraper/test_dedup.py` — covers DISC-04 upsert + changelog
- [ ] `tests/test_scraper/test_validator.py` — covers DISC-05 schema validation
- [ ] `tests/test_scraper/test_canary.py` — covers DISC-05 canary verification
- [ ] `tests/test_scraper/test_scheduler.py` — covers scheduler setup + manual trigger
- [ ] `tests/test_scraper/conftest.py` — fixtures: sample HTML pages, mock API responses, DB session
- [ ] `tests/test_scraper/fixtures/` — sample HTML files from real Devpost pages for parser tests
- [ ] `tests/test_db/test_new_models.py` — covers new DB models (Prize, Sponsor, etc.)
- [ ] Framework install: `uv add playwright beautifulsoup4 lxml httpx apscheduler playwright-stealth` + `uv run playwright install chromium`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Devpost scrape produces real data | DISC-01 | Requires internet + live Devpost | Run `uv run python -m hackeragent.scraper.run` and verify DB has hackathon records |
| Randomized delays between requests | DISC-01 | Timing-dependent, hard to unit test reliably | Observe logs during live scrape for delay entries |
| Raw HTML snapshots saved to disk | DISC-05 | Filesystem side effect | Check snapshot directory after live scrape run |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
