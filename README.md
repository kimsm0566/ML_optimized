# Codex Research Assistant Setting

This repository stores a reusable snapshot of a documentation-first harness for agent-assisted research work.

## Focus

The workspace is tuned for three recurring jobs:

- research trend surveys
- paper reading, explanation, and summarization
- paper implementation and reproduction

## Current Active Experiment

- Target: Su 2025 AHFLP reproduction for `Figure 5` and `Figure 7`.
- Out of current scope: `Figure 3` and `Table II`, unless explicitly reopened.
- Required gate: after implementing or exporting Fig.5/Fig.7, directly compare the generated figures with the paper's Fig.5/Fig.7.

## Harness Principles

- keep `AGENTS.md` short and stable
- use `docs/` as the system of record
- prefer simple workflows before adding agentic complexity
- separate source-backed claims from locally validated results
- treat plans, specs, and validation notes as first-class artifacts

## Key Documents

- `AGENTS.md`
  - short root policy file
- `docs/agent_behavior_rules.md`
  - practical execution rules for the agent
- `docs/research_harness_summary.md`
  - high-level workflow and evidence model
- `docs/agent_operating_model.md`
  - why the harness is structured this way and how autonomy is managed
- `docs/surveys/README.md`
  - how to store trend-survey artifacts
- `docs/papers/README.md`
  - how to store paper notes
- `docs/experiments/README.md`
  - how to store implementation and reproduction attempts

## Snapshot Update

This snapshot was originally created on `2026-04-03` from a communication-constrained ML research workflow and was adapted on `2026-04-06` into a more general research-assistant harness informed by recent work on harness engineering, autonomous agents, and AGI framing.
