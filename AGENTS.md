# AGENTS.md

## Mission

This repository should support agent-assisted research work in three modes:

- research trend surveys
- paper reading, explanation, and summarization
- paper implementation and reproduction

Primary objective:

- help the user reach a source-grounded understanding quickly
- turn papers and ideas into executable artifacts with minimal ambiguity

Secondary objective:

- keep work reproducible, attributable, and easy for future agents to continue
- preserve a clear boundary between source claims, our synthesis, and validated local results

Treat every claim as one of:

- source-backed claim
- our interpretation or synthesis
- locally validated result

## How To Use This File

- Use this file as the short entry point, not the full manual.
- Keep detailed process, workflow, and evaluation guidance under `docs/`.
- Keep Markdown documentation under `docs/`, not under `src/`, unless there is a strong reason not to.

## Repository Reality

- Code should live under `src/`.
- Documentation should live under `docs/`.
- If documentation and code disagree, trust observable code behavior and update the relevant docs in the same task.

## Read First

- `docs/agent_behavior_rules.md`
- `docs/research_harness_summary.md`
- `docs/agent_operating_model.md`

## Current Active Experiment

- Active implementation target: Su 2025 AHFLP `Figure 5` and `Figure 7` only.
- `Figure 3` and `Table II` are reference-only unless the user explicitly reopens them.
- After any Fig.5/Fig.7 implementation, rerun, or export, compare generated outputs directly against the paper's Fig.5/Fig.7 before claiming success.
- Source of truth: `docs/experiments/ACTIVE_PLAN.md` and `docs/experiments/2026-04-07_16-48_v01_joint-adaptive-hfl-edge-cloud/SPEC.md`.

## Default Workflow

1. Start from a clear hypothesis.
2. Identify the task mode: survey, paper note, or implementation.
3. For surveys, gather dated sources and synthesize points of agreement, disagreement, and uncertainty.
4. For paper notes, separate author claims from our interpretation and implementation implications.
5. For substantial implementation or reproduction work, use a dated, versioned folder under `docs/experiments/`.
6. Draft `PLAN.md` before large edits or runs so the approach is reviewable, including the intended Docker and GPU setup.
7. After alignment, write or update `SPEC.md` when fixed conditions and validation criteria matter.
8. Run implementation and evaluation work inside Docker with GPU enabled; if GPU execution is unavailable, stop and document the blockage instead of silently falling back to CPU.
9. Implement the smallest runnable slice first.
10. Validate proportionally and record meaningful outcomes.
11. Report wins, regressions, ambiguities, and unknowns.

## Evidence Rules

- Literature statements should be traceable to cited sources.
- Implementation statements should be traceable to code and validation.
- Do not present a paper's claimed result as our reproduced result unless we verified it locally.
- Do not present a partially implemented idea as a faithful reproduction.

## Reproducibility Rules

When changing implementation or evaluation logic, preserve or explicitly re-document:

- dataset
- preprocessing
- model or algorithm
- training budget
- evaluation procedure
- container image and launch assumptions
- dependency or framework assumptions
- GPU requirement and device assumptions
- prompt or tool assumptions when agent behavior affects outputs
- seed set
- result path

Do not silently change defaults that would invalidate earlier comparisons.

## Evaluation Rules

- Surveys should distinguish facts, synthesis, and speculation.
- Paper notes should distinguish what the authors stated from what we infer.
- Implementation claims should be proportional to the validation level.
- Prefer matched comparisons when judging two implementations.
- If fixed conditions differ from the baseline or reference, label the run exploratory rather than claim-making.

## Validation Expectations

- Docs-only changes: verify links, paths, and cross-references.
- Python changes: run `python -m py_compile` on touched files.
- Implementation or eval logic changes: run the smallest feasible smoke check and state exactly what was and was not validated.

## Documentation Policy

- `AGENTS.md` should stay short and stable.
- Detailed operational knowledge belongs in `docs/`.
- Plans are first-class artifacts.
- Put trend surveys under `docs/surveys/`.
- Put per-paper notes under `docs/papers/`.
- Keep file and folder names ASCII-friendly even when document bodies are written in Korean.
