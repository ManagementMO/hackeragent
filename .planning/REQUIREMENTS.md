# Requirements: HackerAgent

**Defined:** 2026-03-11
**Core Value:** Autonomously produce and submit complete, competitive hackathon projects that win prizes -- the entire pipeline from discovery to submission runs without human intervention.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Discovery & Scraping

- [x] **DISC-01**: System continuously scrapes Devpost for open/upcoming online hackathons via headless browser
- [x] **DISC-02**: System extracts structured metadata from each hackathon (prizes, sponsors, deadlines, rules, judging criteria, required tech)
- [x] **DISC-03**: System tracks hackathon deadlines in UTC and triggers pipeline stages with sufficient lead time
- [x] **DISC-04**: System deduplicates hackathons and detects updates to previously scraped hackathons
- [x] **DISC-05**: System validates scraped data against a schema to detect Devpost UI drift or corrupt data

### Intelligence & Strategy

- [ ] **INTL-01**: System scores and ranks hackathons by expected ROI (prize pool, competition density, sponsor alignment, time budget)
- [ ] **INTL-02**: System analyzes past winning Devpost projects to identify patterns (tech choices, presentation quality, feature depth)
- [ ] **INTL-03**: System maps recurring sponsors across hackathons and maintains integration templates for frequent sponsors
- [ ] **INTL-04**: System estimates competition difficulty per hackathon (registrant count, prize attractiveness, historical submission volume)
- [ ] **INTL-05**: System reverse-engineers judging criteria from hackathon descriptions and weights project features accordingly
- [ ] **INTL-06**: System identifies optimal prize targets per hackathon (sponsor prizes with fewer competitors vs grand prizes)

### Ideation & Planning

- [ ] **IDEA-01**: System generates project ideas tailored to each hackathon's theme, sponsors, and judging criteria
- [ ] **IDEA-02**: System selects optimal tech stack per project based on hackathon requirements and sponsor alignment
- [ ] **IDEA-03**: System designs feature list and architecture for each project idea before code generation begins
- [ ] **IDEA-04**: System targets specific sponsor prizes by designing projects around sponsor API integration

### Code Generation & Validation

- [ ] **CODE-01**: System generates complete, multi-file working projects from idea specs (frontend, backend, API integrations)
- [ ] **CODE-02**: System uses scaffold/template-based approach extending working starters rather than blank-slate generation
- [ ] **CODE-03**: System runs iterative build-test-fix loop (generate -> build -> test -> feed errors back -> repeat) until code passes
- [ ] **CODE-04**: System performs smoke tests on generated projects (start server, hit endpoints, verify basic functionality)
- [ ] **CODE-05**: System integrates sponsor APIs with working authentication and actual API calls (not just mentions)
- [ ] **CODE-06**: System applies professional UI polish (Tailwind/shadcn, responsive design, dark mode, animations)
- [ ] **CODE-07**: System generates architecture diagrams (Mermaid/D2) from project structure
- [ ] **CODE-08**: System scans code for hardcoded secrets before any push to GitHub

### Deployment & Hosting

- [ ] **DEPL-01**: System auto-deploys projects to live hosting (Vercel for frontend, Render for backends) with working URLs
- [ ] **DEPL-02**: System creates public GitHub repositories with clean commit history and professional READMEs
- [ ] **DEPL-03**: System injects environment variables and API keys securely at deploy time
- [ ] **DEPL-04**: System manages deployment lifecycle (provision -> live -> judging -> dormant -> terminated)
- [ ] **DEPL-05**: System enforces per-project cost ceilings and auto-sleeps deployments after judging period

### Demo & Media

- [ ] **DEMO-01**: System generates AI demo videos with screen recording of the live deployed app
- [ ] **DEMO-02**: System creates narration scripts from actual project features and generates TTS voiceover
- [ ] **DEMO-03**: System composes final video with intro/outro, screen recording, and voiceover via FFmpeg
- [ ] **DEMO-04**: System captures 3-5 polished screenshots of different app views/states
- [ ] **DEMO-05**: System only generates video after confirming the deployed app passes smoke tests (no video > bad video)

### Submission Automation

- [ ] **SUBM-01**: System fills and submits Devpost submission forms via browser automation (name, tagline, description, links, media)
- [ ] **SUBM-02**: System generates Devpost writeup sections ("What it does", "How we built it", "Challenges", etc.) with authentic, specific details
- [ ] **SUBM-03**: System accurately selects built-with tags matching actual technologies used (especially sponsor tech)
- [ ] **SUBM-04**: System selects appropriate challenge tracks / prize categories per hackathon
- [ ] **SUBM-05**: System uses stealth browser techniques (human-like delays, mouse movement, anti-fingerprinting) to avoid bot detection
- [ ] **SUBM-06**: System saves submission as draft first, verifies completeness, then publishes

### Quality Assurance

- [ ] **QUAL-01**: System self-evaluates submission quality against a scoring rubric before submitting
- [ ] **QUAL-02**: System rejects or iterates on submissions below quality threshold (fewer polished entries > many broken ones)
- [ ] **QUAL-03**: System validates that all Devpost required fields are populated and links are functional before submission

### Orchestration & Pipeline

- [x] **ORCH-01**: System manages full pipeline lifecycle per hackathon via database-driven state machine (discovered -> submitted)
- [ ] **ORCH-02**: System handles failures with retry logic, fallback strategies, and graceful degradation per pipeline
- [ ] **ORCH-03**: System runs maximum parallel hackathon pipelines limited by configurable resource caps
- [x] **ORCH-04**: System persists all state transitions for crash recovery (resume from exact failure point)
- [ ] **ORCH-05**: System enforces per-pipeline cost budgets and circuit breakers for LLM API calls

### LLM Integration

- [x] **LLM-01**: System supports multiple LLM providers (Claude, GPT, open-source) via unified abstraction layer
- [ ] **LLM-02**: System routes tasks to optimal models (cheap models for boilerplate, expensive for code gen/ideation)
- [ ] **LLM-03**: System handles provider failover with automatic fallback chains
- [ ] **LLM-04**: System tracks token usage and cost per provider per pipeline

### Monitoring & Dashboard

- [ ] **DASH-01**: Web dashboard shows real-time pipeline status for all active hackathons
- [ ] **DASH-02**: Dashboard displays submission history, deployment inventory, and win/loss tracking
- [ ] **DASH-03**: Dashboard shows cost metrics and ROI analytics per hackathon entry
- [ ] **DASH-04**: System sends notifications (Discord/Slack/email) for key events (submitted, won, errors, budget alerts)
- [ ] **DASH-05**: System monitors post-submission results and parses winner announcements from Devpost

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Multi-Account & Scale

- **SCALE-01**: System manages multiple Devpost accounts for parallel independent entries
- **SCALE-02**: System supports multi-platform (HackerEarth, MLH) hackathon discovery

### Advanced Strategy

- **STRAT-01**: System runs A/B strategy tests (writeup styles, project complexity levels) and measures win rates
- **STRAT-02**: System builds predictive model of win probability based on historical data

### Mobile & UX

- **UX-01**: Mobile-responsive monitoring interface or native mobile app

## Out of Scope

| Feature | Reason |
|---------|--------|
| In-person / on-site hackathons | Online only -- no physical presence capability |
| Manual human approval gates | Defeats autonomous operation; use automated quality gates instead |
| Custom LLM fine-tuning | Prompt engineering with foundation models is sufficient; fine-tuning adds weeks of work for marginal gain |
| Fake team member profiles | Devpost TOS violation, disqualification risk |
| Original ML model training in generated projects | Too slow and unreliable; use pre-trained models and APIs |
| Complex multi-service generated architectures | Simple polished projects beat complex broken ones; judges spend 5-10 min per submission |
| Real-time collaboration features | Single-operator autonomous system; no multi-user needed |
| Mobile native app | Responsive web dashboard covers monitoring needs |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| ORCH-01 | Phase 1: Foundation & Infrastructure | Complete |
| ORCH-04 | Phase 1: Foundation & Infrastructure | Complete |
| LLM-01 | Phase 1: Foundation & Infrastructure | Complete |
| DISC-01 | Phase 2: Discovery Engine | Complete |
| DISC-02 | Phase 2: Discovery Engine | Complete |
| DISC-03 | Phase 2: Discovery Engine | Complete |
| DISC-04 | Phase 2: Discovery Engine | Complete |
| DISC-05 | Phase 2: Discovery Engine | Complete |
| INTL-01 | Phase 3: Intelligence & Strategy | Pending |
| INTL-02 | Phase 3: Intelligence & Strategy | Pending |
| INTL-03 | Phase 3: Intelligence & Strategy | Pending |
| INTL-04 | Phase 3: Intelligence & Strategy | Pending |
| INTL-05 | Phase 3: Intelligence & Strategy | Pending |
| INTL-06 | Phase 3: Intelligence & Strategy | Pending |
| IDEA-01 | Phase 4: Ideation & Project Planning | Pending |
| IDEA-02 | Phase 4: Ideation & Project Planning | Pending |
| IDEA-03 | Phase 4: Ideation & Project Planning | Pending |
| IDEA-04 | Phase 4: Ideation & Project Planning | Pending |
| LLM-02 | Phase 4: Ideation & Project Planning | Pending |
| CODE-01 | Phase 5: Code Generation Engine | Pending |
| CODE-02 | Phase 5: Code Generation Engine | Pending |
| CODE-03 | Phase 5: Code Generation Engine | Pending |
| CODE-04 | Phase 5: Code Generation Engine | Pending |
| CODE-05 | Phase 5: Code Generation Engine | Pending |
| CODE-06 | Phase 5: Code Generation Engine | Pending |
| CODE-07 | Phase 5: Code Generation Engine | Pending |
| CODE-08 | Phase 5: Code Generation Engine | Pending |
| DEPL-01 | Phase 6: Deployment Pipeline | Pending |
| DEPL-02 | Phase 6: Deployment Pipeline | Pending |
| DEPL-03 | Phase 6: Deployment Pipeline | Pending |
| DEPL-04 | Phase 6: Deployment Pipeline | Pending |
| DEPL-05 | Phase 6: Deployment Pipeline | Pending |
| DEMO-01 | Phase 7: Demo & Media Production | Pending |
| DEMO-02 | Phase 7: Demo & Media Production | Pending |
| DEMO-03 | Phase 7: Demo & Media Production | Pending |
| DEMO-04 | Phase 7: Demo & Media Production | Pending |
| DEMO-05 | Phase 7: Demo & Media Production | Pending |
| SUBM-01 | Phase 8: Submission & Quality Gates | Pending |
| SUBM-02 | Phase 8: Submission & Quality Gates | Pending |
| SUBM-03 | Phase 8: Submission & Quality Gates | Pending |
| SUBM-04 | Phase 8: Submission & Quality Gates | Pending |
| SUBM-05 | Phase 8: Submission & Quality Gates | Pending |
| SUBM-06 | Phase 8: Submission & Quality Gates | Pending |
| QUAL-01 | Phase 8: Submission & Quality Gates | Pending |
| QUAL-02 | Phase 8: Submission & Quality Gates | Pending |
| QUAL-03 | Phase 8: Submission & Quality Gates | Pending |
| ORCH-02 | Phase 9: Pipeline Operations & Resilience | Pending |
| ORCH-03 | Phase 9: Pipeline Operations & Resilience | Pending |
| ORCH-05 | Phase 9: Pipeline Operations & Resilience | Pending |
| LLM-03 | Phase 9: Pipeline Operations & Resilience | Pending |
| LLM-04 | Phase 9: Pipeline Operations & Resilience | Pending |
| DASH-01 | Phase 10: Dashboard & Monitoring | Pending |
| DASH-02 | Phase 10: Dashboard & Monitoring | Pending |
| DASH-03 | Phase 10: Dashboard & Monitoring | Pending |
| DASH-04 | Phase 10: Dashboard & Monitoring | Pending |
| DASH-05 | Phase 10: Dashboard & Monitoring | Pending |

**Coverage:**
- v1 requirements: 53 total
- Mapped to phases: 53
- Unmapped: 0

---
*Requirements defined: 2026-03-11*
*Last updated: 2026-03-11 after roadmap creation*
