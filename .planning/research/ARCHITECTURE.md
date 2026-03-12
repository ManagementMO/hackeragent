# Architecture Patterns

**Domain:** Autonomous multi-agent hackathon pipeline (discovery, analysis, code generation, deployment, submission)
**Researched:** 2026-03-11
**Confidence:** MEDIUM -- architecture patterns are well-established for pipeline orchestration and multi-agent systems, but specific integration points (Devpost submission, video generation) rely on training data without live verification.

## Recommended Architecture

### High-Level: Pipeline-of-Agents with Central Orchestrator

The system is a **directed acyclic pipeline** with a **central orchestrator** managing multiple specialized agent workers. This is not a peer-to-peer multi-agent swarm -- it is a sequential pipeline with parallelism at the hackathon level (many hackathons processed simultaneously, each flowing through the same pipeline stages).

```
                        +------------------+
                        |   ORCHESTRATOR   |
                        |  (Pipeline Mgr)  |
                        +--------+---------+
                                 |
          +------+------+--------+--------+------+------+
          |      |      |        |        |      |      |
          v      v      v        v        v      v      v
       +-----+ +-----+ +------+ +------+ +----+ +----+ +------+
       |Disc.| |Anal.| |Idea  | |Build | |Dep.| |Vid.| |Sub.  |
       |Agent| |Agent| |Agent | |Agent | |Agt | |Agt | |Agent |
       +-----+ +-----+ +------+ +------+ +----+ +----+ +------+
          |      |      |        |        |      |      |
          v      v      v        v        v      v      v
       +----------------------------------------------------------+
       |              SHARED STATE STORE (Database)                |
       +----------------------------------------------------------+
```

**Why pipeline-of-agents over alternatives:**

- **Not a swarm/chat pattern** (CrewAI-style agent conversations): The pipeline is deterministic -- discovery always precedes analysis, which precedes ideation. Agents don't negotiate; they execute stages.
- **Not a monolith**: Each stage has radically different I/O (web scraping vs. code generation vs. browser automation). Separation enables independent scaling, failure isolation, and technology-appropriate tooling per stage.
- **Not microservices**: Overkill for v1. These are logical components in a single deployable, communicating via shared database state, not HTTP APIs. Extract to services only if scaling demands it.

### Component Boundaries

| Component | Responsibility | Input | Output | Communicates With |
|-----------|---------------|-------|--------|-------------------|
| **Orchestrator** | Pipeline lifecycle, scheduling, parallelism, retry/error handling | Timer ticks, DB state | Pipeline state transitions | All agents (dispatches work) |
| **Discovery Agent** | Scrape Devpost for active/upcoming hackathons, extract metadata | Devpost listing pages | Hackathon records (name, dates, prizes, rules URL, sponsors) | Orchestrator, DB |
| **Analysis Agent** | Deep-analyze a specific hackathon: prizes, judging criteria, sponsor requirements, past winners | Hackathon record + detail pages | Hackathon analysis (strategy scores, prize targets, tech recommendations) | Orchestrator, DB, LLM |
| **Ideation Agent** | Generate project ideas optimized for a specific hackathon's analysis | Hackathon analysis | Ranked project ideas with tech stack, pitch angle, sponsor alignment | Orchestrator, DB, LLM |
| **Build Agent** | Generate complete working project: code, tests, README, docs | Project idea + tech stack | Git repository with working code | Orchestrator, DB, LLM, Filesystem |
| **Deployment Agent** | Deploy project to live hosting, configure domain/URL | Git repository | Live URL, deployment metadata | Orchestrator, DB, Cloud APIs (Vercel/Railway) |
| **Video Agent** | Generate demo video: screen recording of live app + AI voiceover | Live URL, project description | Video file (MP4) | Orchestrator, DB, Browser, TTS API |
| **Submission Agent** | Fill out and submit Devpost entry form via browser automation | All prior outputs (URL, video, writeup, GitHub link) | Submission confirmation | Orchestrator, DB, Browser (Playwright) |
| **Dashboard** | Real-time web UI showing pipeline status, hackathons, submissions, wins | DB reads | Web pages, WebSocket updates | DB (read-only), Notification system |
| **Notification Service** | Send alerts on key events (submitted, won, failed) | Event stream | Discord/Slack/email messages | Orchestrator (event listener) |

### Data Flow

The pipeline is a linear flow with feedback loops for retry:

```
1. DISCOVER
   Devpost listings --> scrape --> Hackathon records --> DB

2. ANALYZE (per hackathon)
   Hackathon record --> scrape detail page --> LLM analysis --> HackathonAnalysis --> DB

3. IDEATE (per hackathon)
   HackathonAnalysis --> LLM ideation --> ProjectIdea[] --> DB
   (Select best idea based on scoring)

4. BUILD (per project)
   ProjectIdea --> LLM code generation (iterative) --> Git repo on disk --> DB reference
   (Multiple LLM calls: scaffold, implement features, write tests, write README)

5. DEPLOY (per project)
   Git repo --> push to GitHub --> deploy to hosting --> LiveURL --> DB

6. VIDEO (per project)
   LiveURL + ProjectDescription --> browser recording + TTS --> VideoFile --> DB/storage

7. SUBMIT (per project)
   All artifacts --> Devpost form fill via browser --> SubmissionConfirmation --> DB

8. MONITOR (ongoing)
   Check submission status --> detect wins --> notify --> DB
```

**Parallelism model:**
- Multiple hackathons flow through the pipeline simultaneously
- Each hackathon is independent (no cross-hackathon dependencies)
- Within a hackathon, stages are sequential (build requires ideation output)
- Concurrency limit set per stage (e.g., max 5 builds, max 3 deployments at once)
- The orchestrator manages a work queue per stage with configurable concurrency

### Information Schema (Core Data Entities)

```
Hackathon {
  id, devpost_url, name, description,
  start_date, end_date, submission_deadline,
  prizes: Prize[],
  sponsors: Sponsor[],
  rules_url, themes: string[],
  status: discovered | analyzing | analyzed | ideating | building | deploying | submitting | submitted | judging | won | lost,
  discovered_at, last_updated
}

HackathonAnalysis {
  hackathon_id,
  prize_breakdown: { prize_name, amount, criteria, competition_level }[],
  winning_patterns: { tech_stack, presentation_style, sponsor_integration }[],
  recommended_strategy: string,
  target_prizes: string[],
  difficulty_score: number,
  roi_score: number
}

ProjectIdea {
  hackathon_id,
  name, description, pitch,
  tech_stack: string[],
  sponsor_apis: string[],
  estimated_build_hours: number,
  novelty_score, sponsor_fit_score, feasibility_score,
  status: proposed | selected | building | built | deployed | submitted
}

Project {
  idea_id, hackathon_id,
  repo_path, github_url,
  live_url, deployment_provider,
  video_url, video_path,
  devpost_submission_url,
  build_log: BuildStep[],
  status, errors
}
```

## Patterns to Follow

### Pattern 1: State Machine Pipeline with Database-Driven Work Queue

**What:** Each hackathon/project moves through a finite state machine. The orchestrator polls the database for items in each state and dispatches work to the appropriate agent. State transitions are atomic DB updates.

**When:** Always. This is the core execution pattern.

**Why:**
- Crash recovery: If the process dies, in-progress items are detected and retried on restart
- Visibility: Dashboard queries the same state to show progress
- Scalability: Multiple orchestrator instances can run (with DB-level locking) if needed later

**Example:**
```typescript
// Orchestrator loop (simplified)
async function orchestratorTick() {
  // Find hackathons ready for each stage
  const toAnalyze = await db.hackathons.findMany({ status: 'discovered', limit: 5 });
  const toIdeate = await db.hackathons.findMany({ status: 'analyzed', limit: 5 });
  const toBuild = await db.projects.findMany({ status: 'selected', limit: 3 });
  const toDeploy = await db.projects.findMany({ status: 'built', limit: 3 });
  const toVideo = await db.projects.findMany({ status: 'deployed', limit: 2 });
  const toSubmit = await db.projects.findMany({ status: 'video_ready', limit: 3 });

  // Dispatch to agents (respecting concurrency limits)
  await Promise.allSettled([
    ...toAnalyze.map(h => analysisAgent.run(h)),
    ...toIdeate.map(h => ideationAgent.run(h)),
    ...toBuild.map(p => buildAgent.run(p)),
    ...toDeploy.map(p => deployAgent.run(p)),
    ...toVideo.map(p => videoAgent.run(p)),
    ...toSubmit.map(p => submissionAgent.run(p)),
  ]);
}

// Run on interval
setInterval(orchestratorTick, 30_000);
```

### Pattern 2: LLM Provider Abstraction Layer

**What:** A unified interface that wraps all LLM calls, allowing provider swapping (Claude, GPT, open-source) without changing agent code.

**When:** Every LLM interaction.

**Why:** The project requirement explicitly mandates LLM modularity. Different tasks may benefit from different models (e.g., Claude for code generation, GPT-4o for analysis, a cheap model for boilerplate).

**Example:**
```typescript
interface LLMProvider {
  complete(prompt: string, options: LLMOptions): Promise<LLMResponse>;
  chat(messages: Message[], options: LLMOptions): Promise<LLMResponse>;
  stream(messages: Message[], options: LLMOptions): AsyncIterable<string>;
}

interface LLMOptions {
  model?: string;        // Override default model
  temperature?: number;
  maxTokens?: number;
  responseFormat?: 'text' | 'json';
}

// Router that picks provider based on task
class LLMRouter {
  private providers: Map<string, LLMProvider>;
  private taskConfig: Map<string, { provider: string; model: string }>;

  async complete(task: string, prompt: string, options?: LLMOptions) {
    const config = this.taskConfig.get(task) ?? this.defaultConfig;
    const provider = this.providers.get(config.provider);
    return provider.complete(prompt, { model: config.model, ...options });
  }
}

// Usage in agents
const analysis = await llm.complete('hackathon-analysis', analysisPrompt);
const code = await llm.complete('code-generation', codePrompt);
```

### Pattern 3: Browser Automation Pool with Session Management

**What:** A pool of Playwright browser contexts managed centrally, shared across agents that need web interaction (Discovery, Analysis, Video, Submission).

**When:** Any agent that interacts with web pages.

**Why:** Browser instances are expensive. A pool prevents resource exhaustion and enables session reuse (maintaining Devpost login state).

**Example:**
```typescript
class BrowserPool {
  private browser: Browser;
  private contexts: BrowserContext[] = [];
  private available: BrowserContext[] = [];
  private devpostSession?: BrowserContext; // Persistent authenticated session

  async acquire(): Promise<BrowserContext> {
    if (this.available.length > 0) return this.available.pop()!;
    if (this.contexts.length < this.maxContexts) {
      const ctx = await this.browser.newContext();
      this.contexts.push(ctx);
      return ctx;
    }
    // Wait for one to become available
    return this.waitForAvailable();
  }

  async release(ctx: BrowserContext): Promise<void> {
    this.available.push(ctx);
  }

  async getDevpostSession(): Promise<BrowserContext> {
    // Reuse persistent session with stored auth state
    if (!this.devpostSession) {
      this.devpostSession = await this.browser.newContext({
        storageState: './devpost-auth.json'
      });
    }
    return this.devpostSession;
  }
}
```

### Pattern 4: Iterative Code Generation with Validation Loop

**What:** The Build Agent doesn't generate code in one shot. It scaffolds, then iteratively implements features, running validation (lint, type-check, test, build) after each step, feeding errors back to the LLM.

**When:** The Build Agent phase.

**Why:** One-shot code generation fails for anything non-trivial. The iterative loop with real compiler/test feedback is what makes LLM-generated code actually work.

**Example:**
```typescript
async function buildProject(idea: ProjectIdea): Promise<string> {
  // Step 1: Scaffold
  const scaffold = await llm.complete('code-gen', scaffoldPrompt(idea));
  await writeFiles(scaffold);

  // Step 2: Implement features iteratively
  for (const feature of idea.features) {
    let attempts = 0;
    let lastError = '';

    while (attempts < MAX_RETRIES) {
      const code = await llm.complete('code-gen', featurePrompt(feature, lastError));
      await writeFiles(code);

      const validation = await runValidation(); // npm run build && npm test
      if (validation.success) break;

      lastError = validation.stderr;
      attempts++;
    }
  }

  // Step 3: Generate README and docs
  const readme = await llm.complete('docs-gen', readmePrompt(idea));
  await writeFile('README.md', readme);

  return repoPath;
}
```

### Pattern 5: Artifact Storage with Lifecycle Management

**What:** Generated artifacts (code repos, videos, deployment configs) are stored in a structured filesystem with metadata in the database, and have lifecycle policies (cleanup after judging ends).

**When:** Build, Deploy, Video stages.

**Why:** Without lifecycle management, storage grows unbounded. Projects deployed for judging should be deprovisioned after results are announced to control hosting costs.

**Example:**
```
/artifacts/
  /hackathon-{id}/
    /project-{id}/
      /repo/          # Generated source code
      /video/          # Demo video files
      /screenshots/    # Screenshots for Devpost
      metadata.json    # Links to deployment, submission
```

## Anti-Patterns to Avoid

### Anti-Pattern 1: Agent-to-Agent Direct Communication

**What:** Agents calling each other directly, bypassing the orchestrator.

**Why bad:** Creates hidden dependencies, makes debugging impossible, prevents the orchestrator from managing concurrency and retries. If the Build Agent directly invokes the Deploy Agent, the orchestrator loses visibility and control.

**Instead:** All inter-stage communication goes through the database. Agents write outputs, orchestrator reads state, orchestrator dispatches next stage.

### Anti-Pattern 2: Monolithic LLM Prompt (God Prompt)

**What:** A single massive prompt that tries to do analysis + ideation + code generation in one LLM call.

**Why bad:** Exceeds context windows, produces worse results than focused prompts, makes debugging and iteration impossible, wastes tokens on retries (re-running the whole thing vs. just the failing step).

**Instead:** Each agent has focused, composable prompts. The Build Agent itself may make 10-50 LLM calls for a single project (scaffold, each feature, tests, docs).

### Anti-Pattern 3: Synchronous Pipeline (Process One Hackathon at a Time)

**What:** Waiting for hackathon A to complete the entire pipeline before starting hackathon B.

**Why bad:** Build + Deploy + Video for one project could take 30-60 minutes. With 50+ active hackathons, sequential processing means most deadlines are missed.

**Instead:** The orchestrator runs all stages concurrently. While Project A is building, Project B can be deploying, Project C can be in video generation. Each stage has its own concurrency pool.

### Anti-Pattern 4: Stateless Pipeline (No Crash Recovery)

**What:** Running the pipeline as an in-memory workflow without persisting state.

**Why bad:** A crash at the video generation step for a project that took 20 minutes to build means starting over from scratch. In a 24/7 system, crashes are inevitable.

**Instead:** State machine with database persistence. Every state transition is recorded. On restart, the orchestrator resumes from where each item left off.

### Anti-Pattern 5: Hardcoded Tech Stacks for Generated Projects

**What:** Always generating React + Node.js projects regardless of hackathon context.

**Why bad:** Different hackathons reward different things. A blockchain hackathon needs Solidity. An AI hackathon needs Python/ML. A mobile hackathon needs React Native. The Analysis Agent's output should drive tech stack selection.

**Instead:** The Ideation Agent selects tech stack based on the Analysis Agent's findings. The Build Agent has templates/strategies for multiple stacks.

## Component Architecture Detail

### Orchestrator

The brain of the system. Not an LLM agent itself -- it is deterministic control flow code.

```
Orchestrator
  |-- SchedulerService        # Cron-like: "run discovery every 6 hours"
  |-- PipelineManager         # State machine transitions
  |-- ConcurrencyController   # Max N jobs per stage
  |-- RetryPolicy             # Exponential backoff, max retries per stage
  |-- DeadlineTracker         # Alert if pipeline won't finish before submission deadline
  |-- MetricsCollector        # Track success rates, timing, costs
```

**Key design decision:** The orchestrator is NOT an LLM. It is deterministic code that manages workflow. LLMs are tools used by individual agents, not the control plane.

### Discovery Agent

```
DiscoveryAgent
  |-- DevpostScraper          # Playwright-based scraper for devpost.com/hackathons
  |-- HackathonParser         # Extract structured data from hackathon pages
  |-- Deduplicator            # Don't re-discover known hackathons
  |-- DeadlineFilter          # Skip hackathons with < N hours remaining
  |-- QualityFilter           # Skip hackathons with no prizes or unclear rules
```

**Scraping approach:** Playwright over raw HTTP because Devpost uses client-side rendering. Pages need JavaScript execution to fully render hackathon details.

### Analysis Agent

```
AnalysisAgent
  |-- DetailScraper           # Scrape full hackathon page (rules, prizes, judges)
  |-- WinnerScraper           # Scrape past winners from similar hackathons
  |-- PrizeAnalyzer           # LLM: score prizes by value/competition ratio
  |-- StrategyGenerator       # LLM: recommend approach (sponsor prize vs. grand)
  |-- ROIScorer               # Calculate expected value based on prize pool and competition
```

### Build Agent (Most Complex)

```
BuildAgent
  |-- StackSelector           # Choose tech stack based on hackathon analysis
  |-- Scaffolder              # Generate project skeleton (templates + LLM)
  |-- FeatureImplementor      # LLM: implement features one at a time
  |-- ValidationRunner        # Run build, lint, test after each change
  |-- ErrorCorrector          # Feed errors back to LLM for fix
  |-- DocGenerator            # LLM: README, comments, architecture docs
  |-- GitManager              # Init repo, commit, push to GitHub
```

**Build isolation:** Each project builds in its own directory with its own node_modules/venv. Use containerization (Docker) if resource isolation becomes critical, but start with filesystem isolation.

### Video Agent

```
VideoAgent
  |-- ScreenRecorder          # Playwright: navigate app, record screen
  |-- ScriptGenerator         # LLM: write narration script from project description
  |-- TTSEngine               # Text-to-speech (ElevenLabs, OpenAI TTS, etc.)
  |-- VideoComposer           # FFmpeg: combine screen recording + audio + title cards
  |-- QualityChecker          # Verify video is watchable (duration, resolution, audio)
```

### Submission Agent

```
SubmissionAgent
  |-- WriteupGenerator        # LLM: compose Devpost-format writeup
  |-- FormFiller              # Playwright: fill out Devpost submission form
  |-- MediaUploader           # Upload screenshots, video to Devpost
  |-- SubmissionVerifier      # Confirm submission was accepted
```

## Technology Boundaries

### What Needs Browser Automation (Playwright)
- Discovery Agent: scraping Devpost listings
- Analysis Agent: scraping hackathon detail pages
- Video Agent: recording screen of live app
- Submission Agent: filling Devpost forms

### What Needs LLM
- Analysis Agent: interpreting prize structures, identifying patterns
- Ideation Agent: generating project ideas
- Build Agent: code generation, documentation
- Video Agent: narration script
- Submission Agent: writeup composition

### What Needs Cloud APIs
- Deployment Agent: Vercel/Railway/Netlify API for deployment
- Build Agent: GitHub API for repo creation
- Video Agent: TTS API (ElevenLabs/OpenAI)
- Notification Service: Discord/Slack webhooks, email API

### What Is Pure Application Logic
- Orchestrator: scheduling, state management, concurrency
- Dashboard: web server, WebSocket, data queries

## Scalability Considerations

| Concern | At 5 hackathons/week | At 50 hackathons/week | At 200+ hackathons/week |
|---------|----------------------|-----------------------|------------------------|
| **LLM costs** | ~$50-100/week (manageable) | ~$500-1000/week (optimize prompts, use cheaper models for boilerplate) | Requires model routing -- expensive models for critical tasks only |
| **Build concurrency** | Sequential is fine | Need 5-10 parallel builds | Need job queue with worker pools, possibly multiple machines |
| **Deployment hosting** | Manual cleanup OK | Lifecycle management essential | Auto-teardown after judging, cost monitoring per-project |
| **Browser instances** | 1-2 contexts enough | Pool of 5-10 contexts | Dedicated browser server, consider cloud browser service |
| **Database** | SQLite is fine | PostgreSQL recommended | PostgreSQL with connection pooling |
| **Storage** | Local filesystem | Local with cleanup | Object storage (S3/R2) for videos and artifacts |

## Suggested Build Order

Build order is driven by data dependencies (later stages need earlier stages' output) and value validation (verify core assumptions before investing in later stages).

```
Phase 1: Foundation + Discovery
  - Database schema + migrations
  - Orchestrator skeleton (state machine, scheduler)
  - Discovery Agent (Devpost scraper)
  - LLM abstraction layer (one provider)
  WHY FIRST: Everything depends on having hackathons to process and a pipeline to move them through.

Phase 2: Analysis + Ideation
  - Analysis Agent (detail scraper + LLM analysis)
  - Ideation Agent (project idea generation)
  - Dashboard v1 (read-only status view)
  WHY SECOND: Validates the intelligence layer. Can manually review analysis quality before auto-building.

Phase 3: Build + Deploy
  - Build Agent (code generation + validation loop)
  - GitHub integration (repo creation, push)
  - Deployment Agent (Vercel/Railway)
  WHY THIRD: Highest complexity. Needs working discovery + analysis to produce meaningful input.

Phase 4: Video + Submission
  - Video Agent (screen recording + TTS + composition)
  - Submission Agent (Devpost form automation)
  - Writeup generation
  WHY FOURTH: Depends on deployed, working projects. This closes the loop.

Phase 5: Polish + Monitoring
  - Dashboard v2 (real-time updates, metrics)
  - Notification system
  - Win tracking + ROI analytics
  - Deployment lifecycle (auto-teardown)
  - Multi-provider LLM routing
  WHY LAST: Operational polish. System is functional without this; this makes it sustainable.
```

**Critical dependency chain:** Discovery --> Analysis --> Ideation --> Build --> Deploy --> Video --> Submit. Each stage must be working before the next is meaningful.

**Parallel build opportunity:** Dashboard can be built alongside any phase. Notification service can be added at any point.

## Sources

- Architecture patterns based on established pipeline orchestration (Temporal, Airflow-style DAGs), multi-agent LLM system patterns (function-calling agents with tool use), and browser automation best practices (Playwright pool management).
- Confidence: MEDIUM overall. Patterns are well-established, but specific integrations (Devpost form structure, video generation pipeline) will need validation during implementation.
- LOW confidence areas: Video generation pipeline specifics (screen recording + TTS + FFmpeg composition is achievable but integration details need phase-specific research). Devpost submission form structure may change and needs live testing.
