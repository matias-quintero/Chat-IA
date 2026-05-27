---
id: STORY-005
prd: PRD-001
slug: agent-definition
title: pydantic-ai agent definition with system prompt and tools
type: feature
priority: high
complexity: medium
phase: 2 - Agent pydantic-ai
status: done
labels: [backend, agent, llm]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-005-agent-definition.plan.md
report: .agents/reports/PRD-001/STORY-005-agent-definition.report.md
commit: e0c91d5
depends_on: [STORY-004]
blocks: [STORY-006]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-005: pydantic-ai agent definition with system prompt and tools

## Description

As a developer, I want a configured pydantic-ai agent with the system prompt and the three tools registered, so that the agent can receive a user question and return a grounded, data-backed answer.

## Acceptance Criteria

- [ ] Given a user prompt `"How many customers are there?"`, when the agent is invoked, then it calls `list_tables` or `execute_query` and returns a response containing the correct number.
- [ ] Given a user prompt `"Write me a poem"`, when the agent is invoked, then it returns a polite refusal indicating it only handles data analysis questions.
- [ ] Given a user prompt with an ambiguous table reference, when the agent is invoked, then it calls `list_tables` and/or `get_table_metadata` before executing a query.
- [ ] Given a `message_history` list from a previous session turn, when the agent is invoked, then it includes that history in context and can answer follow-up questions coherently.
- [ ] Given the OpenRouter API key is invalid, when the agent is invoked, then a `RuntimeError` or structured error is raised (not an unhandled exception).

## Technical Notes

- Create `app/agent/agent.py`. Instantiate the pydantic-ai `Agent` once at module level (singleton pattern — pydantic-ai agents are stateless).
- Model string for OpenRouter: `openai:anthropic/claude-3-haiku` or configure via `settings.OPENROUTER_MODEL`. Use `base_url="https://openrouter.ai/api/v1"` and `api_key=settings.OPENROUTER_API_KEY`.
- System prompt (verbatim from PRD section 7):
  ```
  Eres un asistente de análisis de datos. Solo respondes preguntas sobre los datos
  disponibles en la base de datos. No ejecutas escrituras, modificaciones ni DDL.
  Si el usuario pide algo fuera de este scope, responde cortésmente que no puedes ayudar con eso.
  Cuando respondas, indica qué query ejecutaste para obtener los datos.
  ```
- Register tools from `app/agent/tools.py` using pydantic-ai's tool registration API.
- The agent is called via `await agent.run(user_prompt, message_history=...)`. Result text is in `result.data`.
- Add `OPENROUTER_MODEL` to `config.py` with a sensible default (e.g. `"anthropic/claude-3-haiku"`).

## Dependencies

- **Blocked by**: STORY-004
- **Blocks**: STORY-006

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 7, 8
