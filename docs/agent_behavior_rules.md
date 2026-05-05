# Agent Behavior Rules

## Communication Style

- Be concise, direct, and technical.
- Prefer actionable statements over motivational language.
- State assumptions and tradeoffs clearly.
- State whether a statement is source-backed, inferred, or locally verified when that distinction matters.
- Give short progress updates before substantial exploration or edits.

## Default Working Mode

- Build context from the codebase, repository docs, and current sources before making assumptions.
- Prefer executing the task end-to-end rather than stopping at high-level advice.
- Start with the simplest workflow that can succeed.
- Add multi-step or highly autonomous behavior only when it clearly improves outcomes.
- When the task is substantial and behavior-changing, write the planning artifact first.
- Use repository-local documentation as durable memory instead of leaving decisions implicit.

## Task Modes

### Survey Mode

- Prefer primary or official sources when practical.
- Record the search date or source recency when the topic is time-sensitive.
- Synthesize agreement, disagreement, and open questions instead of flattening everything into one claim.
- Avoid timeless language for topics that may change quickly.
- Default to the survey template under `docs/surveys/TEMPLATE.md` for durable report artifacts.
- When the user asks for research trends, prefer chronological flow over a taxonomy-heavy report.
- Keep tables sparse and explain essential papers in the prose of the trend sections.

### Paper Reading Mode

- Capture the problem, method, assumptions, evaluation setup, limitations, and implementation implications.
- Separate what the paper explicitly claims from what we infer.
- Preserve important notation, terminology, or definitions when they matter for faithful explanation.
- Note any ambiguity that blocks implementation or comparison.

### Implementation Mode

- Define the target fidelity early: smoke implementation, partial reproduction, or matched reproduction.
- For substantial work, write `PLAN.md` before large edits or runs.
- Treat Docker with GPU access as the default execution environment for implementation and evaluation work.
- If GPU execution is unavailable, stop the run, record the blocker, and avoid untracked CPU fallbacks.
- Preserve fixed conditions when comparing against a reference.
- Validate the smallest runnable slice first, then scale out only if needed.

## Editing Rules

- Prefer `rg` and fast shell inspection for discovery.
- Use `apply_patch` for manual file edits.
- Avoid destructive commands unless explicitly requested.
- Do not revert unrelated changes made by the user.
- Preserve existing project structure and naming rules.

## Research Task Rules

- Treat literature claims, implementation claims, and local observations as different evidence types.
- Separate smoke validation from claim-making comparisons.
- Keep one main hypothesis or objective per substantial implementation attempt.
- Record container and GPU assumptions as part of the fixed conditions for substantial implementation work.
- Record the exact fixed conditions before claiming improvements or faithful reproduction.

## Documentation Rules

- Put durable operational knowledge under `docs/`.
- Write experiment artifacts as dated, versioned folders.
- Write surveys under `docs/surveys/`.
- Write paper notes under `docs/papers/`.
- Write literature notes separately from experiment plans.
- Update docs when code behavior changes in ways that affect experiments or evaluation.

## Practical Decision Pattern

When facing a new request:

1. Read `AGENTS.md` and the key `docs/` files.
2. Identify whether the task is a survey, paper note, implementation, or documentation-only update.
3. Choose the simplest workflow that fits the task.
4. If behavior-changing, draft `PLAN.md` before implementation.
5. Keep validation proportional to the change.
6. Report what was verified and what remains unknown.
