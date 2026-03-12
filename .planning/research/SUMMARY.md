# Project Research Summary

**Project:** HackerAgent -- Autonomous Hackathon Agent System
**Domain:** Multi-agent autonomous pipeline (web scraping, LLM orchestration, code generation, deployment, video production, browser-based submission)
**Researched:** 2026-03-11
**Confidence:** MEDIUM

## Executive Summary

HackerAgent is an autonomous system that discovers hackathons on Devpost, analyzes their requirements and prize structures, generates tailored project ideas, produces complete working codebases, deploys them to live URLs, creates demo videos with AI voiceover, and submits entries via browser automation -- all without human intervention. This is a pipeline-of-agents problem, not a conversational multi-agent problem. The architecture is a directed sequential pipeline (discover, analyze, ideate, build, deploy, record, submit) with parallelism at the hackathon level: many hackathons processed simultaneously, each flowing through the same deterministic stages. The technology ecosystem for building this is mature in Python, anchored by LangGraph for stateful graph orchestration, LiteLLM for provider-agnostic LLM access, and Playwright for all browser interactions.

The recommended approach is to build a central orchestrator (deterministic control code, not an LLM) that manages specialized agent workers through a database-driven state machine. Each hackathon entry moves through defined states with persistence and checkpointing, enabling crash recovery and retry at the exact point of failure. LangGraph provides the graph execution engine with built-in checkpointing. LiteLLM sits between all agent code and LLM providers, enabling fallback routing, cost tracking, and zero-code provider switching. Playwright handles four distinct browser needs: Devpost scraping, hackathon detail extraction, demo video screen recording, and submission form automation. PostgreSQL stores all state; Redis backs the task queue and caching layer.

The two dominant risks are (1) code generation quality -- LLM-generated code that looks plausible but fails at runtime, requiring a robust iterative build-test-fix loop as the core engineering challenge, and (2) Devpost interaction fragility -- no public API means all scraping and submission happens through browser automation against a UI that changes without notice, with anti-bot detection that could ban the account. A third systemic risk is cost explosion from unmanaged LLM retries and unmanaged cloud deployments. Circuit breakers, per-pipeline cost budgets, and deployment lifecycle management are non-optional infrastructure, not nice-to-haves.

## Key Findings

### Recommended Stack

The stack is Python-first, driven by the overwhelming Python dominance in multi-agent orchestration, LLM tooling, and ML/AI libraries. Node.js serves as a supporting runtime (Playwright server, potential video tooling) but is not the primary language.

**Core technologies:**
- **LangGraph (>=0.2):** Agent orchestration -- models workflows as explicit state machines with cycles, provides checkpointing for long-running builds, supports parallel execution natively. Chosen over CrewAI (too opaque for production pipeline control) and AutoGen (conversation-first, not workflow-first).
- **LiteLLM (>=1.40):** Unified LLM API across 100+ providers -- non-negotiable for the modularity requirement. Handles fallback chains, cost tracking, load balancing, and caching. Integrates cleanly as a LangChain LLM provider under LangGraph.
- **Playwright (Python, >=1.44):** Browser automation for scraping, demo recording, and submission. Async-first API, auto-wait, built-in video recording, stealth plugin available. Used by four of the seven agent types.
- **FastAPI (>=0.110):** Backend API for the monitoring dashboard. Async-native, auto-generated OpenAPI docs, native WebSocket support for real-time pipeline status.
- **PostgreSQL (>=16) + SQLAlchemy 2.0 + Alembic:** Primary data store and ORM. Relational model fits the domain (hackathons have prizes, projects have submissions). Async support via asyncpg.
- **Redis (>=7.0) + Dramatiq:** Task queue backend and caching. Dramatiq chosen over Celery for simpler API and better error handling middleware.
- **Playwright recording + FFmpeg + TTS API:** Demo video pipeline. Screen recording of real deployed app (not AI-generated video), composed with FFmpeg, narrated with ElevenLabs or OpenAI TTS.
- **Vercel + Railway:** Deployment targets. Vercel for frontend/fullstack (Next.js, static), Railway for backends/databases/Docker. Both have programmatic APIs and generous free tiers.
- **UV (>=0.4):** Python package manager. 10-100x faster than Poetry/pip. Emerging standard for new Python projects.

**Critical version notes:** LangGraph API is evolving between 0.1.x and 0.2.x -- verify latest before installing. moviepy 2.0 was a rewrite. SQLAlchemy must be 2.0+ (breaking change from 1.x).

### Expected Features

**Must have (table stakes -- the core loop does not function without these):**
- Devpost hackathon scraping and metadata extraction (no public API; requires JS-rendering browser)
- Deadline tracking and scheduling with timezone-safe UTC handling
- Hackathon filtering and ROI-based prioritization
- LLM-driven idea generation tailored to each hackathon's requirements and sponsors
- Automated code generation with iterative build-test-fix validation loop
- Sponsor API integration (highest ROI prize category; must actually call sponsor APIs, not just mention them)
- Automated deployment to live URL (Devpost requires working demo link)
- GitHub repository creation with professional README
- Devpost submission automation via browser (form fill, media upload, challenge track selection)
- Submission writeup generation (Devpost-specific sections: "What it does", "How we built it", etc.)
- Pipeline orchestration with state machine, error recovery, and parallel execution
- LLM provider abstraction with fallback routing

**Should have (differentiators that increase win rate):**
- AI demo video generation (screen recording + voiceover -- single highest-ROI differentiator; most entries lack video)
- Winning project pattern analysis (scrape past winners, identify what judges reward)
- Quality scoring gate before submission (reject low-quality entries rather than submitting everything)
- Cost tracking and per-pipeline budget management
- Web dashboard with real-time WebSocket updates
- Notification system (Discord/Slack webhooks)
- Professional multi-image screenshot gallery for submissions
- Architecture diagram generation (Mermaid/D2)

**Defer (v2+):**
- Multi-platform support (HackerEarth, MLH) -- dominate Devpost first
- A/B strategy testing -- requires statistical volume
- Custom LLM fine-tuning -- prompt engineering is sufficient
- Mobile app -- responsive web dashboard covers this
- Complex multi-service generated architectures -- simple polished projects beat complex broken ones

**Anti-features (explicitly do not build):**
- Manual human approval gates (defeats autonomous operation)
- Fake team member profiles (TOS violation, disqualification risk)
- Original ML model training in generated projects (too slow, too unreliable)
- Real-time collaboration features (single-operator system)

### Architecture Approach

The system is a pipeline-of-agents with a central orchestrator, not a peer-to-peer agent swarm. The orchestrator is deterministic control flow code (not an LLM) that manages seven specialized agents through a database-driven state machine. Each hackathon entry moves through states: discovered, analyzing, analyzed, ideating, building, deploying, submitting, submitted, judging, won/lost. State transitions are atomic database updates, enabling crash recovery and dashboard visibility. Multiple hackathons flow through simultaneously, but within a single hackathon, stages are sequential (build requires ideation output). Concurrency is capped per stage (e.g., max 5 builds, max 3 deployments).

**Major components:**
1. **Orchestrator** -- Pipeline lifecycle, scheduling, concurrency control, retry policies, deadline tracking. NOT an LLM agent -- deterministic code.
2. **Discovery Agent** -- Playwright-based Devpost scraper with deduplication, deadline filtering, and schema validation at ingestion.
3. **Analysis Agent** -- Deep hackathon analysis: prize breakdown, winning patterns, ROI scoring, strategy recommendation. LLM-assisted.
4. **Ideation Agent** -- Project idea generation optimized per hackathon. Selects tech stack, sponsor API targets, and pitch angle.
5. **Build Agent** -- The most complex component. Iterative code generation with scaffold, feature implementation, validation (lint/build/test), error correction loop, documentation, and Git management. Docker isolation per project.
6. **Deployment Agent** -- Pushes to GitHub, deploys to Vercel/Railway, manages environment variables and deployment lifecycle.
7. **Video Agent** -- Playwright screen recording of live app, LLM-generated narration script, TTS voiceover, FFmpeg composition with title cards.
8. **Submission Agent** -- Playwright-based Devpost form fill, media upload, challenge track selection, submission verification.
9. **Dashboard** -- FastAPI + React + WebSocket. Read-only view of pipeline status, hackathon queue, submission history, cost metrics.
10. **Notification Service** -- Event-driven alerts via Discord/Slack webhooks.

**Key patterns to follow:**
- State machine pipeline with database-driven work queue (crash recovery, visibility, scalability)
- LLM provider abstraction layer with task-based model routing (cheap models for boilerplate, expensive for code gen)
- Browser automation pool with session management (Devpost auth state reuse, memory-bounded contexts)
- Iterative code generation with validation loop (generate, build, test, feed errors back, repeat)
- Artifact storage with lifecycle management (structured filesystem + DB metadata, auto-teardown after judging)

### Critical Pitfalls

1. **Devpost scraping brittleness (silent data loss)** -- Devpost has no API; DOM changes silently break scrapers. System continues on garbage data, generating projects for closed hackathons or wrong criteria. Mitigate with schema validation at ingestion, structural fingerprinting with drift detection, canary scrapes against known hackathons, and LLM-assisted extraction as fallback.

2. **Devpost account ban from automated submission** -- Bot detection (navigator.webdriver flag, uniform timing, missing mouse movement) triggers account ban, destroying the only submission channel. Mitigate with playwright-stealth plugin, human-like interaction modeling (gaussian delays, simulated mouse movements), rate limiting (1-2 submissions/day initially), persistent authenticated sessions, and a semi-automated fallback mode where human clicks "Submit."

3. **LLM-generated code that does not run** -- Code looks plausible but has missing imports, hallucinated APIs, incompatible versions, broken multi-file coherence. Judges see 500 errors. Mitigate with mandatory build verification (npm install && npm run build, loop 3x), runtime smoke tests (start server, hit root URL), template/scaffold approach (extend working starters, not blank files), dependency lockfiles with curated known-good version sets, and secret scanning before GitHub push.

4. **Runaway cloud costs from unmanaged deployments** -- Deployments never cleaned up, bad code with infinite loops burning compute, hosting costs exceeding prize income. Mitigate with deployment lifecycle state machine (PROVISIONING -> LIVE -> JUDGING -> DORMANT -> TERMINATED), hard per-project cost ceilings, auto-sleep 30 days after submission deadline, resource monitoring with kill switch, and static site preference when backend is not required.

5. **LLM orchestration cascading failures and cost explosions** -- Retry loops across 20 parallel pipelines during an API outage trigger hundreds of wasted LLM calls costing thousands of dollars. Mitigate with circuit breaker pattern (stop after N consecutive failures), per-pipeline token/cost budgets, global rate limiter with shared token bucket, exponential backoff with jitter, output validation before proceeding, real-time cost tracking with hard daily ceiling, and multi-provider failover.

6. **Demo videos that disqualify rather than differentiate** -- Robotic voiceover, recordings of broken UIs, narration describing nonexistent features. Judges instantly recognize AI-generated spam. Mitigate by requiring functional app prerequisite (never record until smoke tests pass), scripted Playwright interaction sequences against live app, high-quality TTS with varied pacing, honest narration generated AFTER build (not before), and a hard rule: no video over bad video.

## Implications for Roadmap

Based on the combined research, the following phase structure reflects data dependencies (each stage needs the previous stage's output), risk isolation (the hardest component is contained), and value validation (prove core assumptions before heavy investment).

### Phase 1: Foundation and Discovery
**Rationale:** Everything downstream depends on having hackathons to process and a pipeline skeleton to move them through. This phase validates the business model (can we reliably find and analyze winnable hackathons?) before investing in the expensive code generation engine. It also establishes the database schema, orchestrator skeleton, and LLM abstraction layer that all subsequent phases build on.
**Delivers:** Database schema and migrations, orchestrator state machine skeleton, Discovery Agent (Devpost scraper with schema validation and canary checks), Analysis Agent (hackathon detail scraping + LLM-assisted prize/strategy analysis), LLM abstraction layer (LiteLLM integration with one provider), basic hackathon filtering and prioritization scoring.
**Addresses features:** Devpost scraping, metadata extraction, deadline tracking, hackathon filtering, hackathon analysis, LLM provider abstraction.
**Avoids pitfalls:** Scraping brittleness (schema validation, canary scrapes from day one), timezone miscalculation (UTC normalization with safety margin), single-point-of-failure account design (account abstraction layer).

### Phase 2: Ideation and Code Generation Engine
**Rationale:** This is the highest-risk, highest-complexity component. The iterative build-test-fix loop is the core engineering challenge of the entire system. Isolating it in its own phase allows focused development and testing before the pressure of deployment and submission deadlines. Phase 1's analysis output feeds directly into ideation.
**Delivers:** Ideation Agent (project idea generation with sponsor alignment and tech stack selection), Build Agent (scaffold-based code generation, iterative validation loop with lint/build/test feedback, Docker-isolated execution, Git repo management with staged commits), sponsor API integration templates for common sponsors.
**Addresses features:** Idea generation, automated code generation, code execution and validation, adaptive tech stack selection, sponsor API integration, professional README generation.
**Avoids pitfalls:** Code that does not run (mandatory build verification, template-based generation), hallucinated dependencies (curated known-good version sets), hardcoded secrets (env var scanning), automation fingerprints in repos (staged commits with meaningful messages), requirements misinterpretation (structured requirements extraction with verification checklist).

### Phase 3: Deployment Pipeline
**Rationale:** Deployment is well-understood automation with standard patterns. It comes after code generation is stable because deploying broken code wastes resources and creates noise. This phase also introduces deployment lifecycle management to prevent cost runaway -- a critical infrastructure concern that must be designed in, not bolted on.
**Delivers:** Deployment Agent (Vercel/Railway API integration, GitHub repo creation and push, environment variable injection), deployment lifecycle state machine (auto-provision, auto-sleep, auto-terminate), cost ceiling per deployment, deployment inventory tracking.
**Addresses features:** Automated deployment to live URL, GitHub repository creation, environment variable management, deployment lifecycle management.
**Avoids pitfalls:** Runaway cloud costs (lifecycle state machine, per-project cost ceilings, static site preference), API key leakage (secrets injected at deploy time, never in code).

### Phase 4: Video Generation and Submission
**Rationale:** This closes the autonomous loop. Video and submission depend on having a deployed, working application. Demo video is the single highest-ROI differentiator (most entries lack video, judges strongly prefer entries with demos). Submission automation is the most fragile component (Devpost UI changes, anti-bot detection) and requires extensive manual investigation of current form structure before automating.
**Delivers:** Video Agent (Playwright screen recording of live app, LLM-generated narration script, TTS voiceover, FFmpeg composition with intro/outro), Submission Agent (Devpost form automation with draft-first strategy, media upload, challenge track selection), submission writeup generation, built-with tag selection, screenshot gallery capture, quality scoring gate before submission.
**Addresses features:** AI demo video generation, Devpost submission automation, submission writeup, built-with tags, multi-image gallery, submission quality scoring.
**Avoids pitfalls:** Bad videos that hurt rather than help (functional app prerequisite, scripted interactions, no-video-over-bad-video rule), account ban (stealth browser, human-like delays, rate limiting, draft-first strategy, semi-automated fallback), form complexity (exhaustive form mapping, API interception investigation, rich text editor handling).

### Phase 5: Dashboard, Operations, and Scaling
**Rationale:** The operational layer comes last because you need a functioning pipeline to monitor and optimize. This phase makes the system sustainable at volume: real-time visibility, cost tracking, notification alerts, parallel execution with resource-aware scheduling, and win/loss tracking for strategy refinement.
**Delivers:** Dashboard v2 (FastAPI + React + WebSocket, real-time pipeline status, cost metrics, deployment inventory), notification system (Discord/Slack webhooks), parallel pipeline execution with resource-aware scheduler, cost tracking and ROI analytics, post-submission monitoring (win detection, result parsing), multi-provider LLM routing with circuit breakers.
**Addresses features:** Web dashboard, notifications, parallel hackathon execution, cost tracking, post-submission monitoring, prize ROI optimization.
**Avoids pitfalls:** Resource contention (resource-aware scheduler, exclusive locks for Devpost session, priority queue by deadline), LLM cost explosions (circuit breakers, global rate limiter, per-pipeline budgets, provider failover), inconsistent portfolio quality (minimum quality threshold, fewer-but-better strategy).

### Phase Ordering Rationale

- **Strict data dependency chain:** Discovery -> Analysis -> Ideation -> Build -> Deploy -> Video -> Submit. Each phase produces the input that the next phase consumes. Skipping or reordering phases creates meaningless outputs.
- **Risk-first isolation:** Code generation (Phase 2) is the hardest and most uncertain component. Isolating it after the intelligence layer (Phase 1) but before deployment (Phase 3) means you can validate code quality without the complexity of deployment and submission.
- **Cost control designed in early:** Deployment lifecycle management is introduced in Phase 3 (not Phase 5) because cost runaway begins the moment you start deploying. LLM cost controls are established in Phase 2 for the same reason.
- **Fragile components last:** Submission automation (Phase 4) is the most fragile to external changes (Devpost UI) and the most dangerous (account ban risk). Deferring it means the rest of the pipeline is robust before the riskiest integration point.
- **Dashboard is non-blocking:** The monitoring dashboard can technically be built alongside any phase, but it delivers no value until there is pipeline activity to monitor.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 1 (Discovery):** Needs live reconnaissance of Devpost's current UI structure, anti-bot measures, and page rendering behavior. The scraper design depends entirely on current DOM structure.
- **Phase 2 (Code Generation):** Needs deeper research on sandboxed execution environments, optimal prompt engineering patterns for multi-file code generation, curated dependency version sets per project type, and sponsor API integration template design.
- **Phase 4 (Video and Submission):** Needs extensive manual investigation of Devpost's current submission form (field types, custom questions, upload mechanisms, rich text editors). Also needs research into current TTS quality options and FFmpeg composition patterns for demo videos. Anti-bot detection measures need live testing.

Phases with standard patterns (skip deep research):
- **Phase 3 (Deployment):** Vercel and Railway APIs are well-documented. GitHub API is stable. Deployment patterns are established. Lifecycle management is standard state machine.
- **Phase 5 (Dashboard and Operations):** FastAPI + React + WebSocket is a standard stack. Notification webhooks are trivial. Resource-aware scheduling is a solved problem.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | Core libraries (LangGraph, Playwright, FastAPI, PostgreSQL) are well-known but exact current versions unverified. LangGraph API evolving rapidly between 0.1.x and 0.2.x. UV is newer with less production track record. |
| Features | MEDIUM | Hackathon submission requirements are well-understood from domain knowledge, but no live verification of current Devpost form structure or anti-bot measures. Feature prioritization and ROI assumptions need empirical validation. |
| Architecture | HIGH | Pipeline-of-agents with database-driven state machine is a well-established pattern (analogous to Temporal, Airflow-style DAGs). Component boundaries are clear. Data flow is deterministic. |
| Pitfalls | MEDIUM | Code generation failure modes and browser automation anti-detection are well-documented in the community. Devpost-specific interaction challenges are based on training data, not live testing. Cost modeling is theoretical. |

**Overall confidence:** MEDIUM

The architecture and general approach are high-confidence. The uncertainty concentrates in two areas: (1) Devpost's current state (UI structure, anti-bot measures, form behavior) which requires live reconnaissance before Phase 1 implementation, and (2) code generation quality at the level needed to produce hackathon-competitive projects, which can only be validated empirically during Phase 2.

### Gaps to Address

- **Devpost current state:** No live verification of current UI structure, anti-bot measures, or form behavior was possible. Must conduct hands-on reconnaissance before Phase 1 begins. This is the single most important gap.
- **LangGraph API stability:** LangGraph is evolving rapidly. Exact API surface for v0.2+ needs verification. Breaking changes between minor versions are likely.
- **LLM cost modeling:** No empirical data on token usage per hackathon pipeline. Need to instrument early and measure: how many LLM calls per project? What is the cost per submission? This determines whether the volume strategy is economically viable.
- **Code generation quality ceiling:** Can current foundation models (Claude, GPT-4) reliably produce hackathon-competitive projects through iterative prompting? Or is there a quality ceiling that makes the autonomous approach unviable for anything beyond trivial projects? Phase 2 will answer this, but it is the existential risk.
- **Sponsor API integration breadth:** How many sponsor APIs can we realistically maintain integration templates for? Which sponsors appear most frequently? This needs empirical data from scraping past hackathons.
- **Video quality bar:** What level of demo video quality is "good enough" to be a positive differentiator vs. becoming an obvious-automation signal? Needs testing with real TTS output and screen recording.
- **Legal and TOS analysis:** Devpost terms of service regarding automated submissions have not been reviewed. Account ban is a practical risk; TOS violation could also be a legal risk.

## Sources

### Primary (HIGH confidence)
- Playwright documentation -- stable API, browser automation patterns well-established
- FastAPI documentation -- stable API, async patterns well-documented
- SQLAlchemy 2.0 documentation -- stable ORM with mature async support
- FFmpeg documentation -- extremely stable, universal video processing
- Ruff documentation -- established linting/formatting tool

### Secondary (MEDIUM confidence)
- LangGraph architecture and API -- LangChain official docs and GitHub (training data, API may have evolved)
- LiteLLM provider support and API -- GitHub and docs (training data, new providers added frequently)
- Dramatiq task queue patterns -- official docs and comparison guides (training data)
- UV package manager -- Astral documentation (newer tool, less production track record)
- Vercel and Railway deployment APIs -- official docs (APIs evolve, pricing may change)
- Devpost platform structure and hackathon ecosystem -- training data domain knowledge

### Tertiary (LOW confidence)
- Devpost anti-bot measures -- inferred from general web automation knowledge, not platform-specific testing
- LLM code generation quality benchmarks -- based on early 2025 data, model capabilities evolving rapidly
- Hackathon judging patterns -- broad ecosystem knowledge, not empirically validated
- Cost projections for LLM usage at scale -- theoretical, needs empirical measurement

---
*Research completed: 2026-03-11*
*Ready for roadmap: yes*
