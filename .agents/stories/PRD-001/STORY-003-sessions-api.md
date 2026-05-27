---
id: STORY-003
prd: PRD-001
slug: sessions-api
title: Sessions REST API — CRUD endpoints
type: feature
priority: high
complexity: medium
phase: 1 - Backend foundation
status: done
labels: [backend, api, sessions]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-003-sessions-api.plan.md
report: .agents/reports/PRD-001/STORY-003-sessions-api.report.md
commit: 1db2616
depends_on: [STORY-002]
blocks: [STORY-006, STORY-007]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-003: Sessions REST API — CRUD endpoints

## Description

As a frontend developer, I want REST endpoints to create, list, retrieve, and delete chat sessions, so that the UI can manage conversation sessions without touching the database directly.

## Acceptance Criteria

- [ ] Given no sessions exist, when `GET /api/v1/sessions` is called, then it returns `[]` with HTTP 200.
- [ ] Given a `POST /api/v1/sessions` with body `{"name": "Análisis Q1"}`, when the request completes, then it returns the created session with `id`, `name`, `created_at`, `updated_at` and HTTP 201.
- [ ] Given a session with ID 1 and 3 messages, when `GET /api/v1/sessions/1` is called, then it returns the session with `messages` array ordered by `created_at` ASC.
- [ ] Given a session ID that does not exist, when `GET /api/v1/sessions/999` is called, then it returns HTTP 404.
- [ ] Given a session with messages, when `DELETE /api/v1/sessions/1` is called, then it returns HTTP 204 and both the session and its messages are removed.
- [ ] Given multiple sessions, when `GET /api/v1/sessions` is called, then sessions are returned ordered by `updated_at` DESC.

## Technical Notes

- Follow the `pais` pattern from `backend/AGENTS.md`: router calls service only; service raises `HTTPException`; repository returns `None` on not found.
- `app/services/session.py`: `_get_or_404()` helper raises `HTTPException(404)` when session not found.
- `app/routers/sessions.py`: register under `/api/v1/sessions` in `main.py`. Use `response_model` with `SessionRead`.
- `POST` returns HTTP 201 (`status_code=201`).
- `DELETE` returns HTTP 204 (`response_class=Response`, no body).
- `name` field on session is optional (can be `None`); the frontend may auto-generate a name.
- Log each request with `logging.getLogger("api.router.sessions")`.

## Dependencies

- **Blocked by**: STORY-002
- **Blocks**: STORY-006, STORY-007

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 7, 10
