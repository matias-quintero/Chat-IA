---
id: STORY-006
prd: PRD-001
slug: chat-endpoint
title: Chat service and POST /api/v1/chat endpoint
type: feature
priority: high
complexity: medium
phase: 2 - Agent pydantic-ai
status: done
labels: [backend, api, agent, sessions]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-006-chat-endpoint.plan.md
report: .agents/reports/PRD-001/STORY-006-chat-endpoint.report.md
commit: 92fbdf1
depends_on: [STORY-003, STORY-005]
blocks: [STORY-008]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-006: Chat service and POST /api/v1/chat endpoint

## Description

As a user, I want to send a message to the agent via the API and receive a response grounded in the database, so that the chat feature is end-to-end functional from the backend perspective.

## Acceptance Criteria

- [ ] Given a valid `session_id` and a user message, when `POST /api/v1/chat` is called, then the user message is persisted in SQLite, the agent is invoked, and the assistant response is persisted and returned.
- [ ] Given a session with 3 prior messages, when `POST /api/v1/chat` is called, then the full message history is loaded from SQLite and passed to the agent as `message_history`.
- [ ] Given an invalid `session_id`, when `POST /api/v1/chat` is called, then HTTP 404 is returned.
- [ ] Given the agent raises an error (e.g. tool failure, LLM API error), when `POST /api/v1/chat` is called, then HTTP 500 is returned with a user-friendly error message (no stack trace in response body).
- [ ] Given the agent responds successfully, when the response is returned, then it includes `session_id`, `response` (the assistant's text), and `query_executed` (the SQL query the agent ran, if any, else `null`).

## Technical Notes

- Create `app/schemas/chat.py`: `ChatRequest(session_id: int, message: str)` and `ChatResponse(session_id: int, response: str, query_executed: str | None)`.
- Create `app/services/agent.py`:
  1. Load session via `SessionService._get_or_404()`.
  2. Load messages via `MessageRepository.get_by_session()`.
  3. Convert `Message` rows to pydantic-ai `ModelMessage` format for `message_history`. User messages → `UserPromptPart`; assistant messages → `TextPart` inside `ModelResponse`.
  4. Persist the user message (role=`"user"`) before calling the agent.
  5. Call `await agent.run(user_prompt=message, message_history=history)`.
  6. Persist the assistant response (role=`"assistant"`).
  7. Update session `updated_at` timestamp.
  8. Return `ChatResponse`.
- `query_executed`: the agent may include the SQL in its response text. For MVP, parse the last code block from `result.data` that looks like SQL, or return `null` if none found.
- Create `app/routers/chat.py`, register under `/api/v1` in `main.py`.
- Wrap the agent call in `try/except` — log the full error server-side, return HTTP 500 with `{"detail": "El agente no pudo procesar la solicitud."}`.

## Dependencies

- **Blocked by**: STORY-003, STORY-005
- **Blocks**: STORY-008

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 6, 7, 10
