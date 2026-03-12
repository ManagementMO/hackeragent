# Technology Stack

**Project:** HackerAgent -- Autonomous Hackathon Agent System
**Researched:** 2026-03-11
**Overall Confidence:** MEDIUM (versions based on training data through early 2025; verify exact latest versions before installing)

---

## Recommended Stack

### Language & Runtime

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| Python | 3.12+ | Primary language | Multi-agent frameworks (LangGraph, CrewAI), ML/AI libraries, Playwright, and deployment tooling all center on Python. The agent orchestration ecosystem is overwhelmingly Python-first. TypeScript would be viable but creates friction with the AI/ML tooling layer. | HIGH |
| Node.js | 20 LTS | Supporting runtime for Playwright server, potential video tooling | Playwright's Python bindings call into a Node server under the hood; some video/deployment CLIs are Node-native. Not the primary language, but needed in the toolchain. | HIGH |

### Multi-Agent Orchestration Framework

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **LangGraph** | >=0.2 | Agent orchestration, workflow graphs, state management | LangGraph is the right choice over CrewAI and AutoGen for this project. Here's why: (1) It models agent workflows as explicit state machines with cycles, which maps perfectly to the hackathon pipeline (discover -> analyze -> ideate -> build -> deploy -> record -> submit, with retry loops at each stage). (2) It provides checkpointing and persistence out of the box, critical for long-running builds that may take hours. (3) It supports human-in-the-loop breakpoints (useful for debugging even if production is fully autonomous). (4) It handles parallel execution natively for running multiple hackathon pipelines simultaneously. (5) It is maintained by LangChain Inc with strong momentum and community. | HIGH |

**Why NOT CrewAI:** CrewAI's role-based abstraction ("give agents personas") is elegant for demos but too opaque for a production system where you need precise control over retries, state transitions, error handling, and resource allocation per pipeline stage. When a build fails, you need to inspect and retry at the exact graph node, not re-run an entire "crew."

**Why NOT AutoGen (Microsoft):** AutoGen focuses on multi-agent conversation patterns (agents talking to each other). This project needs workflow orchestration with deterministic stages, not open-ended agent dialogue. AutoGen's conversation-first model makes it hard to enforce the sequential pipeline with branching that HackerAgent needs.

**Why NOT raw LangChain:** LangChain (the chain library) is fine for simple prompt chains but doesn't provide the stateful graph execution, persistence, and parallel branching that LangGraph adds. Use LangGraph which builds on LangChain's primitives.

### LLM Provider Abstraction

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **LiteLLM** | >=1.40 | Unified LLM API across Claude, OpenAI, open-source | LiteLLM provides a single `completion()` interface that works with 100+ LLM providers. This is non-negotiable for the modularity requirement. It handles: (1) Unified API -- same code calls Claude, GPT-4, Llama, Mistral. (2) Fallback chains -- if Claude rate-limits, automatically try GPT-4. (3) Cost tracking -- built-in token counting and cost estimation per call, essential for ROI optimization. (4) Load balancing -- distribute calls across multiple API keys/providers. (5) Caching -- avoid redundant LLM calls. | HIGH |

**Why NOT direct SDKs (anthropic, openai):** Vendor lock-in. The project requirement explicitly demands modular LLM backends. Wrapping each provider yourself is reinventing LiteLLM poorly.

**Why NOT LangChain's ChatModel abstraction alone:** LangChain's model abstraction works but doesn't give you cost tracking, fallback routing, or load balancing. LiteLLM fills a different niche. Use both: LiteLLM as the provider layer, LangGraph as the orchestration layer. LiteLLM integrates cleanly as a LangChain LLM provider.

### Web Scraping & Browser Automation

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Playwright** (Python) | >=1.44 | Browser automation for Devpost scraping, form submission, screenshot capture | Playwright is the clear winner over Selenium and Puppeteer for this project: (1) Async-first Python API (critical for parallel pipelines). (2) Auto-wait for elements (reduces flaky selectors). (3) Built-in screenshot and video recording of browser sessions. (4) Network interception for monitoring API calls. (5) Multiple browser contexts for parallel submissions. (6) Stealth is achievable with playwright-stealth plugin. | HIGH |
| **BeautifulSoup4** | >=4.12 | HTML parsing for scraped pages | Lightweight HTML parser for extracting structured data from Devpost pages after Playwright fetches them. Faster than keeping a full browser open for simple parsing. | HIGH |
| **httpx** | >=0.27 | Async HTTP client for API calls and simple page fetches | For pages that don't require JavaScript rendering (e.g., Devpost listing pages may have server-rendered content), httpx is faster than spinning up a browser. Async-native, HTTP/2 support. | HIGH |

**Why NOT Selenium:** Selenium's sync-first API and lack of auto-wait make it slower and flakier. Playwright has won the browser automation space.

**Why NOT Puppeteer:** Node.js only. Since the primary language is Python, Playwright's Python bindings are the direct equivalent with better API design.

**Why NOT Scrapy:** Scrapy is for large-scale web crawling, not interactive browser automation. Devpost submission requires filling forms, clicking buttons, uploading files -- Scrapy cannot do this.

### Code Generation Engine

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Claude API** (via LiteLLM) | claude-3.5-sonnet / claude-3-opus or latest | Primary code generation model | Claude consistently produces the highest quality code in benchmarks (SWE-bench, HumanEval). For hackathon projects that need to compile, run, and look polished, code quality matters enormously. Use as primary, fall back to GPT-4 / open-source. | MEDIUM (model names may have updated) |
| **Aider-like approach** (custom) | Custom implementation | Iterative code editing with diff application | Rather than depending on Aider as a library (it's designed as a CLI tool, not a library), implement the core pattern: (1) Generate code with LLM. (2) Run linters/tests. (3) Feed errors back to LLM. (4) Apply fixes. (5) Repeat until passing. This edit-test-fix loop is the core of autonomous coding. | HIGH |
| **Tree-sitter** | >=0.21 | Code parsing and AST manipulation | For understanding generated code structure, extracting function signatures, validating syntax before deployment. Much faster than regex-based code analysis. | MEDIUM |

**Why NOT Aider as a dependency:** Aider is a fantastic CLI tool for human-AI pair programming, but it's designed for interactive use, not as a library to embed. Its git integration assumptions and terminal UI don't fit an autonomous pipeline. Implement the pattern (generate -> test -> fix loop), not the tool.

**Why NOT raw OpenAI Codex / Code Interpreter:** These are sandboxed, rate-limited, and don't give you control over the execution environment. You need to run generated code against real deployment targets.

### Video Generation

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Playwright screen recording** | (bundled) | Capture browser-based demo walkthroughs | Playwright can record video of browser sessions natively. Script a "demo walkthrough" agent that navigates the deployed app, clicks through features, and records it. This produces authentic screen recordings, not synthetic video. | HIGH |
| **FFmpeg** | >=6.0 | Video composition, transitions, title cards, audio mixing | FFmpeg is the universal video processing tool. Use it to: (1) Add intro/outro title cards. (2) Add transitions between scenes. (3) Mix in AI-generated voiceover. (4) Adjust resolution/framerate for Devpost upload. (5) Concatenate multiple screen recording segments. | HIGH |
| **OpenAI TTS API** or **ElevenLabs** | Latest | AI voiceover narration | Generate professional voiceover for demo videos. OpenAI TTS is cheapest and good enough; ElevenLabs has more natural voices if budget allows. Script the narration text with LLM, then synthesize. | MEDIUM |
| **moviepy** | >=2.0 | Pythonic video composition (alternative to raw FFmpeg) | Higher-level Python interface for video editing. Use for programmatic composition (overlays, text, transitions) when FFmpeg command-line gets unwieldy. Wraps FFmpeg under the hood. | MEDIUM |

**Why NOT AI video generation (Sora, Runway, etc.):** Generated AI video looks synthetic and doesn't show your actual running application. Judges want to see YOUR app working. Screen recording of the real deployed app is far more convincing and cheaper. AI video gen is for creative content, not software demos.

**Why NOT manual screen recording tools:** Defeats the "autonomous" requirement. Playwright's built-in recording is fully scriptable.

### Deployment & Infrastructure

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Vercel** (via API/CLI) | Latest CLI | Deploy frontend/fullstack projects | Vercel's API allows programmatic project creation and deployment. Supports Next.js, React, static sites. Free tier is generous for hackathon demos. Auto-SSL, auto-CDN. | HIGH |
| **Railway** (via API/CLI) | Latest CLI | Deploy backend services, databases, Docker containers | Railway handles what Vercel doesn't: backend services, databases, Docker containers. API-first design for programmatic deployment. Pay-per-use pricing good for ephemeral hackathon projects. | HIGH |
| **GitHub API** (via PyGithub or httpx) | REST v3 / GraphQL v4 | Create repos, push code, manage READMEs | Every submission needs a GitHub repo. Use the API to create repos, push generated code, write professional READMEs. PyGithub is the established Python client. | HIGH |
| **Docker** | >=24 | Containerize generated projects for consistent deployment | Some hackathon projects need custom runtimes. Docker ensures the generated code runs identically locally and in production. Railway deploys Docker natively. | HIGH |
| **Pulumi** or **simple scripts** | Latest | Infrastructure-as-code for deployment management | For managing the lifecycle of deployed projects (spin up for submission, spin down after judging). Pulumi supports Python natively, but for v1, simple API calls to Vercel/Railway may suffice -- don't over-engineer. | LOW (evaluate need) |

**Why NOT AWS/GCP/Azure directly:** Massive over-engineering for hackathon demos. Vercel and Railway abstract away infrastructure complexity, have generous free tiers, and deploy in seconds. Save cloud providers for when you need custom infrastructure.

**Why NOT Heroku:** Heroku removed its free tier and is now overpriced for ephemeral projects. Railway is the spiritual successor with better DX.

**Why NOT Netlify:** Netlify is fine but Vercel has better Next.js support and a more capable API for programmatic deployment. Pick one; Vercel wins on ecosystem.

### Database & State Management

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **PostgreSQL** | >=16 | Primary data store for hackathons, projects, submissions, analysis | Relational data model fits the domain perfectly: hackathons have prizes, projects have submissions, submissions have statuses. PostgreSQL handles JSON columns for flexible schema where needed. | HIGH |
| **SQLAlchemy** | >=2.0 | Python ORM and query builder | SQLAlchemy 2.0's new async support and type-safe query API are mature. Handles migrations via Alembic. Standard choice for Python + PostgreSQL. | HIGH |
| **Alembic** | >=1.13 | Database migrations | Paired with SQLAlchemy, Alembic is the standard migration tool. Auto-generates migrations from model changes. | HIGH |
| **Redis** | >=7.0 | Task queue backend, caching, rate limit tracking | Used as the broker for the task queue (Celery/Dramatiq) and for caching LLM responses, rate limit counters, and ephemeral state. | HIGH |

### Task Queue & Background Processing

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Dramatiq** | >=1.16 | Distributed task queue for parallel hackathon pipelines | Dramatiq over Celery because: (1) Simpler, more Pythonic API. (2) Better error handling with middleware system. (3) Reliable delivery with retries built in. (4) Works with Redis broker. Each hackathon pipeline runs as a chain of Dramatiq tasks. | MEDIUM |
| **APScheduler** | >=3.10 | Scheduled jobs (periodic hackathon discovery scans) | Lightweight scheduler for cron-like jobs: scan Devpost every N hours for new hackathons, check submission deadlines, clean up expired deployments. | HIGH |

**Why NOT Celery:** Celery works but has accumulated years of complexity and configuration gotchas. Dramatiq provides the same core functionality with a cleaner API and fewer footguns. For a new project, Dramatiq is the better choice.

**Alternative consideration: Use LangGraph's built-in task management.** LangGraph can manage async execution of graph nodes, which may reduce the need for a separate task queue for the agent pipeline itself. Dramatiq would then only handle infrastructure-level tasks (cleanup, monitoring). Evaluate during Phase 1 whether LangGraph's built-in parallelism is sufficient.

### Web Dashboard

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **FastAPI** | >=0.110 | Backend API for dashboard | FastAPI is the standard Python web framework for API-first applications. Async-native (matches the rest of the stack), auto-generated OpenAPI docs, Pydantic validation. | HIGH |
| **React** + **Vite** | React 18+, Vite 5+ | Dashboard frontend | React for the monitoring dashboard showing hackathon status, pipeline progress, submission history. Vite for fast builds. Keep it simple -- this is an internal monitoring tool, not a product. | MEDIUM |
| **WebSocket** (via FastAPI) | Built-in | Real-time pipeline status updates | Pipeline stages emit events; dashboard subscribes via WebSocket for live progress tracking. FastAPI has native WebSocket support. | HIGH |

**Why NOT Django:** Django's sync-first ORM and template-oriented architecture are a poor fit for an async, API-first system. FastAPI is purpose-built for this.

**Why NOT Streamlit/Gradio:** Quick for prototyping but limited for a real dashboard with WebSocket updates, custom layouts, and production use. Fine for Phase 1 prototyping, but plan to replace.

### Notifications

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **discord.py** or **Discord webhook** | >=2.3 / raw HTTP | Discord notifications | Discord webhooks are the simplest: a single POST request sends a formatted message. No bot framework needed unless you want interactive commands. Start with webhooks. | HIGH |
| **slack-sdk** | >=3.27 | Slack notifications | Slack's Python SDK for posting to channels. Same approach: webhook for v1, full bot later if needed. | HIGH |
| **SendGrid** or **Resend** | Latest | Email notifications | For email alerts (submission confirmed, prize won). Resend is simpler and developer-friendly; SendGrid is more established. Either works. | MEDIUM |

### Testing & Quality

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **pytest** | >=8.0 | Test framework | Standard Python testing. Async support via pytest-asyncio. | HIGH |
| **pytest-asyncio** | >=0.23 | Async test support | Required for testing async LangGraph workflows, Playwright automations, and FastAPI endpoints. | HIGH |
| **Ruff** | >=0.3 | Linting and formatting | Ruff replaces flake8, isort, black, and pyflakes in a single Rust-powered tool. 10-100x faster. The Python ecosystem has largely converged on Ruff for new projects. | HIGH |
| **mypy** | >=1.9 | Type checking | Type safety for a complex multi-agent system is critical. Catch errors before runtime. | HIGH |

### Configuration & Environment

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Pydantic Settings** | >=2.0 | Configuration management | Type-safe configuration from environment variables, .env files, and config files. Validates config at startup -- fail fast on misconfiguration. | HIGH |
| **python-dotenv** | >=1.0 | .env file loading | Load environment variables from .env files. Standard for local development. | HIGH |

### Containerization & Dev Environment

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| **Docker Compose** | >=2.24 | Local development environment | Run PostgreSQL, Redis, and the agent system together locally. Essential for development and testing. | HIGH |
| **UV** | >=0.4 | Python package management | UV is the Rust-powered pip/venv replacement that installs packages 10-100x faster. Emerging as the standard for new Python projects in 2025. Handles dependency resolution, virtual environments, and lockfiles. | MEDIUM |

**Why NOT Poetry:** Poetry is mature but slow compared to UV. UV has reached production stability and is significantly faster for dependency resolution and installation.

**Why NOT pip + venv:** Works but no lockfile, slow resolution, no workspace support. UV is a strict upgrade.

---

## Full Dependency Map

```
LangGraph (orchestration)
  |-- LiteLLM (LLM abstraction)
  |     |-- anthropic (Claude SDK)
  |     |-- openai (OpenAI SDK)
  |     |-- Any other provider SDKs
  |
  |-- Playwright (browser automation)
  |     |-- playwright-stealth (anti-detection)
  |
  |-- FastAPI (web dashboard API)
  |     |-- uvicorn (ASGI server)
  |     |-- websockets
  |
  |-- SQLAlchemy + Alembic (database)
  |     |-- asyncpg (async PostgreSQL driver)
  |
  |-- Dramatiq + Redis (task queue)
  |
  |-- httpx (async HTTP client)
  |-- BeautifulSoup4 (HTML parsing)
  |-- PyGithub (GitHub API)
  |-- moviepy + FFmpeg (video production)
  |-- Pydantic (validation, settings)
  |-- Tree-sitter (code parsing)
```

---

## Alternatives Considered (Summary)

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Agent Framework | LangGraph | CrewAI | Too opaque, persona-based abstraction doesn't fit pipeline orchestration |
| Agent Framework | LangGraph | AutoGen | Conversation-first model, not workflow-first |
| LLM Abstraction | LiteLLM | Direct SDKs | Vendor lock-in, no fallback/routing |
| Browser Automation | Playwright | Selenium | Sync-first, flakier, worse API |
| Browser Automation | Playwright | Scrapy | Can't do interactive form submission |
| Task Queue | Dramatiq | Celery | Celery's complexity and config burden |
| Web Framework | FastAPI | Django | Sync ORM, not API-first |
| Deployment | Vercel + Railway | AWS/GCP | Over-engineering for hackathon demos |
| Deployment | Railway | Heroku | No free tier, poor value |
| Package Manager | UV | Poetry | UV is faster by 10-100x |
| Linting | Ruff | flake8 + black | Ruff consolidates all tools, much faster |
| Video | Playwright recording + FFmpeg | AI video generation (Sora) | Synthetic video doesn't show real app running |

---

## Installation

```bash
# Create project with UV
uv init hackeragent
cd hackeragent

# Core agent orchestration
uv add langgraph langchain-core langchain-community litellm

# LLM provider SDKs (installed as LiteLLM extras)
uv add anthropic openai

# Web scraping & browser automation
uv add playwright beautifulsoup4 httpx
uv run playwright install chromium

# Database
uv add sqlalchemy[asyncio] asyncpg alembic

# Task queue
uv add dramatiq[redis] apscheduler redis

# Web dashboard
uv add fastapi uvicorn[standard] websockets

# Video production
uv add moviepy

# GitHub integration
uv add PyGithub

# Notifications
uv add slack-sdk

# Configuration
uv add pydantic-settings python-dotenv

# Code analysis
uv add tree-sitter

# Dev dependencies
uv add --dev pytest pytest-asyncio pytest-cov ruff mypy httpx

# System dependencies (install separately)
# FFmpeg: apt install ffmpeg (or brew install ffmpeg)
# Docker: install via official instructions
# Node.js 20 LTS: for Playwright server backend
```

---

## Architecture Alignment

This stack is designed around the project's core architectural needs:

1. **Parallel pipelines:** LangGraph's async graph execution + Dramatiq task queue = multiple hackathons processed simultaneously, limited only by LLM rate limits and compute.

2. **LLM modularity:** LiteLLM sits between the agent code and any LLM provider. Switching from Claude to GPT-4 to Llama is a config change, not a code change.

3. **Resilient long-running processes:** LangGraph checkpointing + Dramatiq retries = a build that fails at hour 2 of 3 can resume, not restart.

4. **Observable:** FastAPI + WebSocket dashboard + structured logging = you can see what every agent is doing at all times.

5. **Cost-aware:** LiteLLM cost tracking + PostgreSQL logging = ROI calculation per hackathon, per provider, per model.

---

## Version Confidence Note

**IMPORTANT:** Exact version numbers in this document are based on training data through early 2025. Before running `uv add`, verify latest versions:

- Run `uv add [package]` without version pins to get latest
- Check PyPI for each package's current version
- LangGraph in particular is evolving rapidly -- check their changelog for breaking changes

Packages where version matters most (breaking changes likely):
- **LangGraph** -- API has been changing between 0.1.x and 0.2.x
- **LiteLLM** -- New provider support added frequently, minor API changes
- **SQLAlchemy** -- 2.0 was a major breaking change from 1.x; ensure 2.0+
- **moviepy** -- 2.0 was a rewrite; ensure you're on 2.0+ API

---

## Sources

- LangGraph architecture: LangChain official documentation and GitHub repository (training data, MEDIUM confidence)
- LiteLLM provider support: LiteLLM GitHub and documentation (training data, MEDIUM confidence)
- Playwright Python API: Microsoft Playwright documentation (training data, HIGH confidence -- stable API)
- FastAPI: Official documentation (training data, HIGH confidence -- stable API)
- SQLAlchemy 2.0: Official documentation (training data, HIGH confidence)
- Dramatiq: Official documentation and comparison guides (training data, MEDIUM confidence)
- UV package manager: Astral documentation (training data, MEDIUM confidence -- newer tool)
- Ruff: Astral documentation (training data, HIGH confidence)
- FFmpeg: Official documentation (training data, HIGH confidence -- extremely stable)
- Deployment platforms: Vercel and Railway official API documentation (training data, MEDIUM confidence -- APIs evolve)
