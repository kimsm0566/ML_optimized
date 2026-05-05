# Evaluation Protocol

This file defines how to evaluate research outputs without overstating confidence.

## Output Types

- survey artifacts
- paper notes
- implementation or reproduction work

## Evidence Levels

- Level 0: static validation
  - links, paths, formatting, and basic consistency checks
- Level 1: source-grounded synthesis
  - statements are attributed to dated sources and uncertainties are explicit
- Level 2: smoke implementation
  - the code path runs far enough to prove basic integration
- Level 3: matched reproduction or comparison
  - the setup is controlled well enough to support a stronger claim

## Survey Checks

- source quality and recency
- clarity about scope and date window
- explicit agreement, disagreement, and open questions
- separation of fact, synthesis, and speculation

## Paper Note Checks

- complete citation and links
- accurate problem and method summary
- explicit assumptions and limitations
- implementation implications are called out separately from paper claims

## Implementation Comparison Contract

Do not compare two implementations as if they were equivalent when any of the following changed without being explicitly controlled for:

- code revision
- container image or container launch configuration
- dependency versions
- dataset or preprocessing
- training budget
- evaluation behavior
- seed set
- hardware assumptions
- GPU model or GPU count
- prompt or tool settings if agent behavior materially affects the run

## Claim Language

- Level 0: "documented" or "statically verified"
- Level 1: "source-backed summary" or "current survey synthesis"
- Level 2: "runs successfully" or "implementation smoke passed"
- Level 3: "candidate reproduction" or "supported comparison", depending on the strength of the control

Avoid strong claim language when the comparison contract is not satisfied.

## Execution Environment Rule

- Standard implementation and evaluation runs should execute inside Docker with GPU enabled.
- If a run does not use Docker or GPU, mark it clearly as blocked, non-standard, or exploratory and avoid presenting it as a matched experiment run.
