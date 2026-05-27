---
id: STORY-001
prd: PRD-001
slug: backend-env-setup
title: Backend environment setup — config, SQLite engine, PostgreSQL placeholder
type: technical
priority: high
complexity: small
phase: 1 - Backend foundation
status: done
labels: [backend, config, infra]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-001-backend-env-setup.plan.md
report: .agents/reports/PRD-001/STORY-001-backend-env-setup.report.md
commit: 162420a
depends_on: []
blocks: [STORY-002, STORY-004]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-001: Backend environment setup — config, SQLite engine, PostgreSQL placeholder

## Description

As a developer, I want the backend project wired with all environment variables, two DB engines (SQLite for sessions, PostgreSQL for analytics), and a working health check, so that every subsequent story can build on a stable foundation.

## Acceptance Criteria

- [ ] Given a `.env` file with `SQLITE_URL`, `PG_DSN`, `OPENROUTER_API_KEY`, `ALLOWED_ORIGINS`, when the backend starts, then all settings are read without error via `pydantic-settings`.
- [ ] Given the backend starts, when `GET /health` is called, then it returns `{"status": "ok"}` with HTTP 200.
- [ ] Given the backend starts, when SQLite engine initializes, then `app.db` is created and `Base.metadata.create_all()` runs without error.
- [ ] Given the backend starts, when the PostgreSQL engine is instantiated, then no error is raised (connection is lazy — actual queries are tested in STORY-004).
- [ ] Given `ALLOWED_ORIGINS=http://localhost:5173`, when a CORS preflight arrives from that origin, then the response includes the correct headers.

## Technical Notes

- Follow `backend/AGENTS.md` pattern: all config in `app/core/config.py` via `pydantic-settings`. Never hardcode values.
- Create `app/core/database.py` for SQLite: engine + `SessionLocal` + `Base` + `get_db()` dependency.
- Create `app/core/pg_database.py` for PostgreSQL: async engine using `psycopg` (`postgresql+psycopg://`). Connection is read-only; set `SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY` on connect.
- `.env.example` must list all four variables.
- `LoggingMiddleware` from existing template adds `X-Request-ID` — keep it registered in `main.py`.
- No Alembic — `Base.metadata.create_all()` on startup is sufficient for SQLite.

## Dependencies

- **Blocked by**: None
- **Blocks**: STORY-002, STORY-004

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 6, 8, 9
