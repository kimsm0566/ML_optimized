# Research Harness Summary

## Core Objective

Maximize the usefulness of an agent for research work while preserving source quality, reproducibility, and validation discipline.

## Harness Principles

- keep a short root `AGENTS.md`
- use `docs/` as the system of record
- prefer progressive disclosure over one giant manual
- start with simple workflows before adding agentic complexity
- separate source-backed claims from locally validated results
- make plans, specs, and validation notes durable
- keep implementation runs containerized and GPU-backed when experiments are executed

## Primary Work Modes

1. Survey mode
   - investigate a topic, map the current landscape, and produce a dated synthesis
2. Paper mode
   - read a paper, explain it clearly, and capture implementation implications
3. Implementation mode
   - reproduce or adapt a paper through the smallest validated code path

## Durable Artifacts

- short root `AGENTS.md`
- `docs/` as the system of record
- dated survey notes
- per-paper notes
- dated implementation folders
- evaluation protocol
- results ledger

## Implementation Lifecycle

1. Choose one concrete objective.
2. Create a dated implementation folder:
   - `YYYY-MM-DD_HH-MM_vNN_short-slug`
3. Write `PLAN.md` for collaboration and review, including the Docker image and GPU execution plan.
4. Convert the agreed plan into `SPEC.md` when fixed conditions matter.
5. Execute implementation and evaluation runs inside Docker with GPU enabled.
6. Implement the smallest runnable slice.
7. Run smoke validation first.
8. Run matched reproduction or comparison only after the path is stable.
9. Record outcomes in `RESULT.md` and the ledger.

## Evidence Model

Evidence types:

- source-backed survey finding
- paper-author claim
- our synthesis or interpretation
- local validation result

## Evaluation Levels

- Level 0: static validation
- Level 1: source-grounded synthesis
- Level 2: smoke implementation
- Level 3: matched reproduction or comparison

## Quality Questions

- Is the statement traceable to a source or a validation artifact?
- Are assumptions and ambiguities made explicit?
- Can a future agent continue from the repository alone?
- Is the claimed level of confidence proportional to the evidence?

## Claim Rules

- Surveys should avoid flattening uncertainty into certainty.
- Paper summaries should not silently add claims absent from the paper.
- Smoke implementations are not faithful reproductions.
- CPU-only fallback runs should be labeled blocked or exploratory, not treated as standard experiment evidence.
- A result should only be promoted when the implementation target and validation level match the claim language.

## Good Operating Habits

- keep docs synchronized with behavior
- prefer small, attributable diffs
- avoid bundled changes that break attribution
- use the repo itself as long-term memory for future agents
