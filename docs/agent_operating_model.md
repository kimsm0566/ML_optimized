# Agent Operating Model

## Why This Document Exists

This document explains how the workspace is intended to operate after being retuned from a narrow communication-efficiency research harness into a broader research-assistant harness.

The goal is not to make the agent "maximally autonomous" in the abstract. The goal is to make the agent reliably useful for three concrete jobs:

- research trend surveys
- paper reading and summarization
- paper implementation and reproduction

## External Findings That Shaped This Harness

### 1. Harness Engineering Matters More Than a Giant Prompt

OpenAI's `Harness engineering: leveraging Codex in an agent-first world` (published `2026-02-11`) argues for a short entry point, repository-local knowledge, first-class plans, and mechanically enforced constraints instead of one giant instruction file.

Operational takeaway for this repo:

- keep `AGENTS.md` short
- store durable decisions in `docs/`
- prefer structure, checks, and feedback loops over prompt bloat

### 2. Simplicity Should Come Before Agentic Complexity

Anthropic's `Building Effective AI Agents` emphasizes starting with simple workflows, adding agentic complexity only when evaluation shows it helps, and designing tools so the agent can use them reliably.

Operational takeaway for this repo:

- do not force every task into a complex autonomous loop
- use the simplest workflow that fits the task
- write tools, templates, and file layouts so the next agent can continue cleanly

### 3. Current Agents Are Improving Fast but Still Have Bounded Reliable Task Horizons

METR's `Measuring AI Ability to Complete Long Tasks` (published `2025-03-19`) argues that the reliable task length of frontier agents has been increasing quickly, but that current systems are still bounded enough that autonomy should be staged and measured rather than assumed.

Operational takeaway for this repo:

- autonomy should scale with task difficulty and verification quality
- use checkpoints, plans, and validation artifacts for longer tasks
- do not confuse longer autonomous runs with guaranteed correctness

### 4. AGI Is Better Tracked as Capability, Generality, and Autonomy Than as a Binary Switch

Google DeepMind's `Levels of AGI for Operationalizing Progress on the Path to AGI` argues for a more operational framing of progress instead of treating AGI as a single yes-or-no label.

Operational takeaway for this repo:

- evaluate the agent by what tasks it can complete, across how many domains, with how much independence
- avoid making inflated claims from one impressive result
- design the harness around measured capability, not slogans

## Derived Operating Policy

### Survey Mode

Use this mode when the user wants a landscape view or recent trend summary.

Expected behavior:

- gather current, dated sources
- prefer official, primary, or otherwise authoritative references
- summarize agreement, disagreement, and uncertainty
- store durable notes under `docs/surveys/` when the result should persist

### Paper Mode

Use this mode when the user wants a paper explained, summarized, or translated into implementation language.

Expected behavior:

- identify the problem, method, assumptions, evaluation setup, and limitations
- separate author claims from our own interpretation
- record implementation implications and ambiguities
- store durable notes under `docs/papers/` when the result should persist

### Implementation Mode

Use this mode when the user wants a paper implemented, reproduced, or adapted.

Expected behavior:

- define the target fidelity early
- write `PLAN.md` before substantial work
- use `SPEC.md` when fixed conditions or validation criteria matter
- run implementation and evaluation commands inside Docker with GPU access enabled
- treat missing GPU access as a blocker to document, not as a reason for silent CPU fallback
- implement the smallest runnable slice first
- validate proportionally and record what remains unverified

## Autonomy Policy

This repo does not treat autonomy as an all-or-nothing setting.

Autonomy should increase when:

- the task is well scoped
- the success condition is legible
- the workspace contains enough local context
- validation is cheap and reliable

Autonomy should decrease when:

- the source material is ambiguous
- the cost of failure is high
- the task depends on unstable external facts
- the implementation target is unclear

In practice, this means:

- short tasks can be handled end-to-end in one pass
- longer tasks should leave durable artifacts
- experiment environments should be reproducible through documented Docker and GPU assumptions
- strong claims require matching evidence

## What Changed In This Repository

Before this update, the repository was centered on communication-efficient ML experiments.

After this update, the repository is centered on a broader research workflow:

- `AGENTS.md` now defines survey, paper, and implementation modes
- `docs/surveys/` now exists for dated trend notes
- `docs/papers/` now exists for per-paper notes
- evaluation language now distinguishes source synthesis from implementation validation
- implementation folders remain under `docs/experiments/`, but are framed around reproduction and substantial engineering work rather than one specific research domain

## Sources

- OpenAI, `Harness engineering: leveraging Codex in an agent-first world`
  - https://openai.com/index/harness-engineering/
- Anthropic, `Building Effective AI Agents`
  - https://www.anthropic.com/news/building-effective-agents
- METR, `Measuring AI Ability to Complete Long Tasks`
  - https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/
- Google DeepMind, `Levels of AGI for Operationalizing Progress on the Path to AGI`
  - https://deepmind.google/research/publications/66938/
