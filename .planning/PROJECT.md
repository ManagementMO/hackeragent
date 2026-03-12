# HackerAgent

## What This Is

An autonomous multi-agent system that continuously discovers online hackathons on Devpost, analyzes winning patterns and prize structures, builds complete submission-ready projects (code + live deployment + AI-generated demo video + polished writeup), and submits them — all without human intervention. Designed to run 24/7 at maximum parallelism, optimizing for prize ROI across a high volume of hackathon entries.

## Core Value

The system autonomously produces and submits complete, competitive hackathon projects that win prizes — the entire pipeline from discovery to submission runs without human intervention.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Continuously discover and catalog online hackathons from Devpost
- [ ] Analyze hackathon prize structures, sponsor requirements, and judging criteria
- [ ] Analyze recent winning projects to identify patterns (tech, presentation, sponsor alignment)
- [ ] Generate project ideas optimized per-hackathon (novelty, sponsor fit, polish potential)
- [ ] Build complete working software projects with adaptive tech stack
- [ ] Auto-deploy projects to live hosting (Vercel, Railway, etc.) with working URLs
- [ ] Push projects to GitHub with professional READMEs and documentation
- [ ] Generate AI demo videos (screen recordings + AI voiceover narration)
- [ ] Compose full Devpost submission writeups (description, tech stack, challenges, etc.)
- [ ] Submit completed projects to Devpost autonomously via user's account
- [ ] Support modular LLM backends (Claude, ChatGPT, open-source) for cost/rate-limit/flexibility
- [ ] Run maximum parallel hackathon pipelines limited only by resources
- [ ] Web dashboard showing active hackathons, project status, submissions, and wins
- [ ] Notification system (Discord/Slack/email) for key events (submitted, won, errors)

### Out of Scope

- In-person / on-site hackathons — online only, no physical presence
- Manual human review before submission — system is fully autonomous
- Mobile app for monitoring — web dashboard is sufficient for v1
- Multi-account management — v1 uses single Devpost account (infrastructure for scaling later)

## Context

- Devpost is the primary hackathon platform; submissions require: project name, description, tech stack, links (GitHub, live demo), media (images/video), and team info
- Winning hackathon projects typically excel at one or more of: polish/presentation, sponsor API integration, and novelty/creativity — the system should analyze which factor matters most per-hackathon
- Demo videos are a strong differentiator; most casual entries skip them
- Sponsor prizes (e.g., "Best use of X API") often have fewer competitors than grand prizes
- Volume strategy: enter as many hackathons as possible, win some by probability
- Budget is uncapped as long as prize ROI is positive
- Incremental delivery: start with discovery + analysis, add building + submission in stages

## Constraints

- **LLM Modularity**: Must not be locked to any single LLM provider — architecture must support swapping/mixing providers
- **Devpost TOS**: System interacts with Devpost; submission flow must handle their UI/API robustly
- **Deployment Costs**: Projects need live hosting; must auto-provision and manage deployment lifecycle (spin down after judging)
- **Video Generation**: Demo videos must be generated programmatically — no manual recording

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Fully autonomous (no human approval gates) | Maximize throughput and hands-off operation | — Pending |
| Volume play over targeted wins | Probability-based strategy, more entries = more wins | — Pending |
| Incremental build (discover first, build later) | Reduce risk, validate analysis before committing to full pipeline | — Pending |
| Adaptive tech stack per hackathon | Different hackathons reward different tech; flexibility wins | — Pending |
| Single account first, multi-account infra later | Start simple, scale when proven | — Pending |

---
*Last updated: 2026-03-11 after initialization*
