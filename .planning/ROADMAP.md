# Roadmap: HackerAgent

## Overview

HackerAgent moves from zero to fully autonomous hackathon submissions across ten phases following the strict data dependency chain: infrastructure, then discovery, analysis, ideation, code generation, deployment, video, and submission -- each stage consuming the previous stage's output. Once the single-hackathon pipeline is complete, operations hardening and the monitoring dashboard make the system sustainable at volume. The phases are ordered to isolate the highest-risk components (code generation, Devpost interaction) so each can be validated independently before the next layer builds on it.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation & Infrastructure** - Database schema, orchestrator state machine skeleton, and LLM abstraction layer
- [x] **Phase 2: Discovery Engine** - Devpost scraping, metadata extraction, deduplication, and schema validation
- [ ] **Phase 3: Intelligence & Strategy** - Hackathon analysis, winning pattern detection, ROI scoring, and prize targeting
- [ ] **Phase 4: Ideation & Project Planning** - Per-hackathon project idea generation, tech stack selection, and sponsor targeting
- [ ] **Phase 5: Code Generation Engine** - Scaffold-based code generation with iterative build-test-fix validation loop
- [ ] **Phase 6: Deployment Pipeline** - Auto-deploy to live hosting, GitHub repo management, and deployment lifecycle control
- [ ] **Phase 7: Demo & Media Production** - AI demo video generation with screen recording, narration, and screenshot capture
- [ ] **Phase 8: Submission & Quality Gates** - Devpost form automation, writeup generation, and pre-submission quality scoring
- [ ] **Phase 9: Pipeline Operations & Resilience** - Parallel execution, retry/failover, circuit breakers, and cost budgets
- [ ] **Phase 10: Dashboard & Monitoring** - Real-time web dashboard, notifications, cost/ROI analytics, and win tracking

## Phase Details

### Phase 1: Foundation & Infrastructure
**Goal**: The system has persistent state, a pipeline lifecycle model, and a provider-agnostic LLM interface that all subsequent agents build on
**Depends on**: Nothing (first phase)
**Requirements**: ORCH-01, ORCH-04, LLM-01
**Success Criteria** (what must be TRUE):
  1. A hackathon entry can be created in the database and moved through pipeline states (discovered, analyzing, building, deploying, submitting, submitted) with each transition persisted
  2. The system can recover from a crash and resume a hackathon pipeline from its last recorded state without data loss
  3. An LLM prompt can be sent through the abstraction layer and receive a response, with the provider swappable via configuration without code changes
  4. Database migrations run cleanly on a fresh database and produce the complete schema
**Plans**: 4 plans

Plans:
- [x] 01-01-PLAN.md — Project bootstrap, Docker Compose, DB schema, models, migrations (ORCH-01)
- [x] 01-02-PLAN.md — LangGraph pipeline state machine with crash recovery (ORCH-04)
- [x] 01-03-PLAN.md — LLM abstraction layer with LiteLLM and FastAPI skeleton (LLM-01)
- [x] 01-04-PLAN.md — Gap closure: fix ENUM casing mismatch and wire nodes to persist DB state (ORCH-01, ORCH-04)

### Phase 2: Discovery Engine
**Goal**: The system continuously finds and catalogs online hackathons from Devpost with structured, validated metadata
**Depends on**: Phase 1
**Requirements**: DISC-01, DISC-02, DISC-03, DISC-04, DISC-05
**Success Criteria** (what must be TRUE):
  1. The system scrapes Devpost and populates the database with open/upcoming online hackathons including prizes, sponsors, deadlines, rules, and judging criteria
  2. Running the scraper again deduplicates hackathons already in the database and detects updates to previously scraped entries
  3. Hackathon deadlines are tracked in UTC and the system identifies hackathons with sufficient remaining time to complete a pipeline
  4. Scraped data is validated against a defined schema, and malformed or incomplete entries are flagged rather than silently ingested
**Plans**: 6 plans

Plans:
- [x] 02-01-PLAN.md — Dependencies, Pydantic validation models, DB schema extension (Prize, Sponsor, Timeline, Judging, ScrapeRun), Alembic migration (DISC-02, DISC-03, DISC-04, DISC-05)
- [x] 02-02-PLAN.md — Devpost API client, Playwright browser manager, listing/detail scrapers, HTML parsers (prizes, sponsors, timeline, judging, metadata), snapshot storage (DISC-01, DISC-02, DISC-03)
- [x] 02-03-PLAN.md — Upsert/dedup with changelog, canary verification, statistical validation, scrape orchestrator, APScheduler, FastAPI endpoints (DISC-01, DISC-04, DISC-05)
- [x] 02-04-PLAN.md — Gap closure: fix parse_timeline call-signature bug, implement lead-time evaluation function (DISC-01, DISC-03)
- [x] 02-05-PLAN.md — UAT gap closure: fix Alembic ENUM idempotency and litellm circular import (DISC-01)
- [ ] 02-06-PLAN.md — UAT gap closure: fix themes dict-to-string coercion so scraped hackathons persist (DISC-01)

### Phase 3: Intelligence & Strategy
**Goal**: The system analyzes hackathons to identify which ones to enter, which prizes to target, and what winning projects look like
**Depends on**: Phase 2
**Requirements**: INTL-01, INTL-02, INTL-03, INTL-04, INTL-05, INTL-06
**Success Criteria** (what must be TRUE):
  1. Each discovered hackathon receives an ROI score based on prize pool, estimated competition density, sponsor alignment, and time budget
  2. The system has analyzed past winning Devpost projects and can report patterns (common tech choices, presentation quality indicators, feature depth)
  3. Recurring sponsors are identified across hackathons with maintained integration templates for frequent sponsors
  4. For a given hackathon, the system recommends specific prize targets (sponsor prizes vs grand prize) with justification based on competition difficulty
  5. Judging criteria are extracted from hackathon descriptions and translated into weighted project feature priorities
**Plans**: TBD

Plans:
- [ ] 03-01: TBD
- [ ] 03-02: TBD
- [ ] 03-03: TBD

### Phase 4: Ideation & Project Planning
**Goal**: The system generates tailored, sponsor-aligned project ideas with architecture and tech stack decisions ready for code generation
**Depends on**: Phase 3
**Requirements**: IDEA-01, IDEA-02, IDEA-03, IDEA-04, LLM-02
**Success Criteria** (what must be TRUE):
  1. Given a scored hackathon, the system generates project ideas that align with the hackathon theme, sponsor requirements, and judging criteria
  2. Each project idea includes a selected tech stack justified by hackathon requirements and sponsor alignment
  3. Each project idea includes a feature list and architecture design (components, data flow) sufficient to drive code generation
  4. Projects targeting sponsor prizes are designed around actual sponsor API integration, not just superficial mentions
  5. LLM tasks are routed to appropriate models (cheap models for boilerplate text, expensive models for ideation and code generation) based on task complexity
**Plans**: TBD

Plans:
- [ ] 04-01: TBD
- [ ] 04-02: TBD
- [ ] 04-03: TBD

### Phase 5: Code Generation Engine
**Goal**: The system produces complete, working, professionally polished software projects from idea specifications
**Depends on**: Phase 4
**Requirements**: CODE-01, CODE-02, CODE-03, CODE-04, CODE-05, CODE-06, CODE-07, CODE-08
**Success Criteria** (what must be TRUE):
  1. Given a project spec, the system generates a complete multi-file project (frontend, backend, API integrations) that builds without errors
  2. Code generation uses scaffold/template starters rather than blank-slate generation, extending known-working project foundations
  3. The iterative build-test-fix loop runs automatically: generate code, attempt build, capture errors, feed errors back to LLM, repeat until the project passes
  4. Generated projects pass smoke tests (server starts, endpoints respond, basic functionality works)
  5. Sponsor APIs are integrated with working authentication and actual API calls that return real data
  6. Projects have professional UI polish (responsive design, consistent styling, dark mode) and generated architecture diagrams
  7. No hardcoded secrets exist in any generated file (verified by automated scanning before any Git operation)
**Plans**: TBD

Plans:
- [ ] 05-01: TBD
- [ ] 05-02: TBD
- [ ] 05-03: TBD
- [ ] 05-04: TBD

### Phase 6: Deployment Pipeline
**Goal**: Generated projects are automatically deployed to live hosting with working URLs and managed through their full lifecycle
**Depends on**: Phase 5
**Requirements**: DEPL-01, DEPL-02, DEPL-03, DEPL-04, DEPL-05
**Success Criteria** (what must be TRUE):
  1. A completed project is auto-deployed to live hosting (Vercel for frontend, Railway for backends) and has a publicly accessible working URL
  2. A public GitHub repository is created with clean commit history and a professional README
  3. Environment variables and API keys are injected securely at deploy time without appearing in code or Git history
  4. Deployments follow a managed lifecycle (provision, live, judging, dormant, terminated) with automatic state transitions
  5. Per-project cost ceilings are enforced and deployments auto-sleep after the judging period ends
**Plans**: TBD

Plans:
- [ ] 06-01: TBD
- [ ] 06-02: TBD
- [ ] 06-03: TBD

### Phase 7: Demo & Media Production
**Goal**: The system produces compelling demo videos and screenshot galleries from live deployed applications
**Depends on**: Phase 6
**Requirements**: DEMO-01, DEMO-02, DEMO-03, DEMO-04, DEMO-05
**Success Criteria** (what must be TRUE):
  1. The system records a screen capture of the live deployed application navigating through key features via scripted Playwright interactions
  2. A narration script is generated from actual project features and converted to voiceover audio via TTS
  3. The final demo video is composed with intro/outro, screen recording, and voiceover synced together via FFmpeg
  4. 3-5 polished screenshots are captured showing different app views and states
  5. Video generation only proceeds after the deployed app passes smoke tests -- no video is produced for broken deployments
**Plans**: TBD

Plans:
- [ ] 07-01: TBD
- [ ] 07-02: TBD
- [ ] 07-03: TBD

### Phase 8: Submission & Quality Gates
**Goal**: The system autonomously submits complete, quality-checked entries to Devpost hackathons
**Depends on**: Phase 7
**Requirements**: SUBM-01, SUBM-02, SUBM-03, SUBM-04, SUBM-05, SUBM-06, QUAL-01, QUAL-02, QUAL-03
**Success Criteria** (what must be TRUE):
  1. The system fills Devpost submission forms via browser automation (name, tagline, description, links, media) and selects appropriate challenge tracks
  2. Submission writeups contain authentic, specific details across all Devpost sections ("What it does", "How we built it", "Challenges", etc.)
  3. Built-with tags accurately match the technologies actually used in the project, especially sponsor technologies
  4. Browser automation uses stealth techniques (human-like delays, mouse movement, anti-fingerprinting) to avoid bot detection
  5. Submissions are saved as draft first, verified for completeness (all required fields populated, all links functional), then published
  6. A quality scoring rubric evaluates each submission before publishing, and entries below the threshold are rejected or iterated upon rather than submitted
**Plans**: TBD

Plans:
- [ ] 08-01: TBD
- [ ] 08-02: TBD
- [ ] 08-03: TBD

### Phase 9: Pipeline Operations & Resilience
**Goal**: The system runs multiple hackathon pipelines in parallel with robust failure handling, cost control, and provider failover
**Depends on**: Phase 8
**Requirements**: ORCH-02, ORCH-03, ORCH-05, LLM-03, LLM-04
**Success Criteria** (what must be TRUE):
  1. Multiple hackathon pipelines run in parallel, limited only by configurable resource caps (concurrent builds, deployments, submissions)
  2. Pipeline failures trigger retry logic with fallback strategies, and individual pipeline failures do not crash or block other pipelines
  3. Per-pipeline cost budgets are enforced with circuit breakers that halt LLM API calls when budgets are exceeded
  4. LLM provider failover works automatically -- when one provider is down or rate-limited, requests route to the next provider in the fallback chain
  5. Token usage and cost are tracked per provider per pipeline, enabling cost analysis per hackathon entry
**Plans**: TBD

Plans:
- [ ] 09-01: TBD
- [ ] 09-02: TBD
- [ ] 09-03: TBD

### Phase 10: Dashboard & Monitoring
**Goal**: Operators have real-time visibility into system activity, submission outcomes, and financial performance
**Depends on**: Phase 9
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05
**Success Criteria** (what must be TRUE):
  1. A web dashboard shows real-time pipeline status for all active hackathons (current stage, progress, time remaining)
  2. Dashboard displays submission history with links to deployed projects, GitHub repos, and Devpost entries
  3. Cost metrics and ROI analytics are visible per hackathon entry (LLM cost, hosting cost, prize value if won)
  4. Notifications fire via Discord/Slack/email for key events (submission completed, prize won, pipeline error, budget alert)
  5. The system monitors post-submission results by parsing winner announcements from Devpost and updating win/loss records
**Plans**: TBD

Plans:
- [ ] 10-01: TBD
- [ ] 10-02: TBD
- [ ] 10-03: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 10

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Infrastructure | 4/4 | Complete | 2026-03-12 |
| 2. Discovery Engine | 5/6 | In Progress | - |
| 3. Intelligence & Strategy | 0/3 | Not started | - |
| 4. Ideation & Project Planning | 0/3 | Not started | - |
| 5. Code Generation Engine | 0/4 | Not started | - |
| 6. Deployment Pipeline | 0/3 | Not started | - |
| 7. Demo & Media Production | 0/3 | Not started | - |
| 8. Submission & Quality Gates | 0/3 | Not started | - |
| 9. Pipeline Operations & Resilience | 0/3 | Not started | - |
| 10. Dashboard & Monitoring | 0/3 | Not started | - |
