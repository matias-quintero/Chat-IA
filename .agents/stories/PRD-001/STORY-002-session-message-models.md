---
id: STORY-002
prd: PRD-001
slug: session-message-models
title: Session and Message SQLAlchemy models + repositories
type: technical
priority: high
complexity: small
phase: 1 - Backend foundation
status: done
labels: [backend, models, database]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-002-session-message-models.plan.md
report: .agents/reports/PRD-001/STORY-002-session-message-models.report.md
commit: 94970bf
depends_on: [STORY-001]
blocks: [STORY-003]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-002: Session and Message SQLAlchemy models + repositories

## Description

As a developer, I want ORM models and repository functions for `Session` and `Message` in SQLite, so that session persistence is available for the API layer.

## Acceptance Criteria

- [ ] Given the backend starts, when `Base.metadata.create_all()` runs, then tables `sessions` and `messages` are created in `app.db` with all columns and constraints.
- [ ] Given a `Session` is created via the repository, when queried by ID, then it returns the correct record including `name`, `created_at`, `updated_at`.
- [ ] Given a `Message` is created with `role="user"` and valid `session_id`, when queried, then it is returned linked to its session.
- [ ] Given a non-existent session ID, when the session repository `get_by_id()` is called, then it returns `None` (no HTTPException raised at repo layer).
- [ ] Given a session is deleted, when the messages repository is queried for that `session_id`, then no messages are returned (cascade delete).

## Technical Notes

- `app/models/session.py`: `Session` model with fields `id` (PK), `name` (str, nullable), `created_at`, `updated_at`. Use SQLAlchemy `func.now()` for defaults.
- `app/models/message.py`: `Message` model with fields `id` (PK), `session_id` (FK → sessions.id, ondelete=CASCADE), `role` (str, `"user"|"assistant"`), `content` (Text), `created_at`.
- `app/repositories/session.py`: `get_all()`, `get_by_id()`, `create()`, `delete()`. Returns `None` on not found — never raises HTTP exceptions.
- `app/repositories/message.py`: `get_by_session()`, `create()`. Results ordered by `created_at` ASC.
- Follow schema naming from `backend/AGENTS.md`: `ResourceBase`, `ResourceCreate`, `ResourceRead` in `app/schemas/session.py` and `app/schemas/message.py`.
- `SessionRead` schema must include `messages: list[MessageRead]` (nested) for the full-session endpoint.

## Dependencies

- **Blocked by**: STORY-001
- **Blocks**: STORY-003

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 6, 7, 10
