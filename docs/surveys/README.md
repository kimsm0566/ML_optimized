# Surveys Directory

Use this directory for dated trend surveys and landscape scans.

This directory defaults to a `flow-first survey report` style:

- explain how the field evolved over time
- keep tables sparse
- compress trends to `3-5`
- separate `Open Problems` from forward-looking `Inference`
- end with a practical reading path

## File Naming

Prefer one Markdown file per survey:

- `YYYY-MM-DD_topic.md`

Examples:

- `2026-04-06_agent-harness-engineering.md`
- `2026-04-06_multimodal-agents.md`

## Default Report Structure

- title
- abstract
- table of contents
- clickable table of contents when possible
- overview
- research flow or historical development
- 3-5 compressed core trends
- open problems
- outlook with explicit inference labeling when needed
- reading path or key-reference guide near the end
- conclusion
- references

## Canonical Section Pattern

1. 개요
2. 이 분야는 어떻게 발전해 왔는가
3. 지금의 핵심 트렌드
4. Open Problems
5. 전망
6. 이 분야를 이해하기 위한 읽기 순서
7. 참고문헌

## Canonical Content Rules

- Prefer chronological flow over taxonomy when the user asks for research trends.
- Keep tables to the minimum needed for scanning. One timeline or one comparison table is usually enough.
- Integrate essential papers and enabling technologies into the prose instead of pushing everything into tables.
- Use `3-5` core trends. More than that usually hurts readability.
- Mark outlook or forward-looking judgment as `[INFERENCE]`.
- End with a reading path when the topic is broad enough that the user may want to study it further.

## Default Template File

Use [TEMPLATE.md](/home/sunmin/codex_setting2/docs/surveys/TEMPLATE.md) as the default starting point for new survey reports.

## Rules

- Prefer primary or official sources when practical.
- Distinguish facts, synthesis, and speculation.
- Prefer chronological flow when the user's main question is how the field evolved.
- Prefer 3-5 compressed trends over long taxonomies.
- Keep tables sparse; use them only when they materially improve scanning.
- If the report includes a table of contents, make section links clickable when the Markdown renderer supports anchors.
- Include the date window and note when a source is an agenda signal rather than settled evidence.
- Label outlook or forward-looking judgments as inference when appropriate.
- When a survey becomes stale, revise it or supersede it with a new dated file.
