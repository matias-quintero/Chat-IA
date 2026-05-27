---
story: STORY-001
prd: PRD-001
slug: backend-env-setup
title: Backend environment setup — config, SQLite engine, PostgreSQL placeholder
type: NEW_CAPABILITY
complexity: LOW
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: Backend environment setup — config, SQLite engine, PostgreSQL placeholder

## Summary

STORY-001 wires the backend for the DB Analytics Chatbot. The existing template uses a single `DATABASE_URL` for SQLite and has no PostgreSQL driver. This plan updates the config to expose `SQLITE_URL`, `PG_DSN`, and `OPENROUTER_API_KEY` via pydantic-settings, patches `database.py` to reference the renamed field, creates a new `pg_database.py` with a lazy async PostgreSQL engine set to read-only, updates `.env.example` with all four required variables, and adds `psycopg[binary]` to dependencies. No new resources or routers are introduced — this is purely infrastructure groundwork.

## User Story

As a developer,
I want the backend wired with all environment variables, two DB engines (SQLite for sessions, PostgreSQL for analytics), and a working health check,
So that every subsequent story can build on a stable foundation.

## Story Reference

- Story file: `.agents/stories/PRD-001/STORY-001-backend-env-setup.md`
- PRD: `.agents/PRDs/PRD-001-db-analytics-chatbot/PRD.md`

## Metadata

| Field | Value |
|-------|-------|
| Type | NEW_CAPABILITY |
| Complexity | LOW |
| Systems Affected | backend/core (config, database, pg_database), requirements.txt, .env.example |
| Story | STORY-001 |
| PRD | PRD-001 |
| Epic Branch | `epic/PRD-001-db-analytics-chatbot` (commit directly on this branch) |

---

## Skills In Use

*(No skills listed in story frontmatter; no domain-specific skills apply.)*

---

## Patterns to Follow

### Config Pattern
```python
# SOURCE: backend/app/core/config.py:5-11
class Settings(BaseSettings):
    app_name: str = "FastAPI Template"
    database_url: str = "sqlite:///./app.db"
    allowed_origins: str = "http://localhost:3000"
    ...
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
```

### Database Engine Pattern
```python
# SOURCE: backend/app/core/database.py:1-23
engine = create_engine(settings.sqlite_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
class Base(DeclarativeBase): pass
def get_db(): ...  # yields session
```

### Main startup pattern (module-level, no lifespan)
```python
# SOURCE: backend/app/main.py:9
Base.metadata.create_all(bind=engine)  # runs before app creation
```

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/core/config.py` | UPDATE | Add `sqlite_url`, `pg_dsn`, `openrouter_api_key`; remove `database_url` |
| `backend/app/core/database.py` | UPDATE | Reference `settings.sqlite_url` instead of `settings.database_url` |
| `backend/app/core/pg_database.py` | CREATE | Async PostgreSQL engine (psycopg3) with read-only session |
| `backend/app/main.py` | UPDATE | Import `pg_database` module to trigger engine instantiation at startup |
| `backend/requirements.txt` | UPDATE | Add `psycopg[binary]>=3.1.0` |
| `backend/.env.example` | UPDATE | Replace with the 4 required variables: SQLITE_URL, PG_DSN, OPENROUTER_API_KEY, ALLOWED_ORIGINS |

---

## Tasks

### Task 1: Update config.py — rename database_url and add new fields

- **File**: `backend/app/core/config.py`
- **Action**: UPDATE
- **Implement**:
  - Rename `database_url: str = "sqlite:///./app.db"` → `sqlite_url: str = "sqlite:///./app.db"`
  - Add `pg_dsn: str = ""` (empty default so startup doesn't fail without PostgreSQL; STORY-004 will validate)
  - Add `openrouter_api_key: str = ""`
  - Keep all other fields unchanged (`app_name`, `app_version`, `debug`, `allowed_origins`, `log_level`, `origins_list`)
- **Mirror**: `backend/app/core/config.py:5-28` — follow existing field/validator pattern
- **Validate**: `python -c "from app.core.config import settings; print(settings.sqlite_url)"` from `backend/`

### Task 2: Update database.py — use settings.sqlite_url

- **File**: `backend/app/core/database.py`
- **Action**: UPDATE
- **Implement**:
  - Change `settings.database_url` → `settings.sqlite_url` (line 7)
  - No other changes needed
- **Mirror**: `backend/app/core/database.py:6-8`
- **Validate**: `python -c "from app.core.database import engine; print(engine.url)"` from `backend/`

### Task 3: Create pg_database.py — async PostgreSQL engine, read-only

- **File**: `backend/app/core/pg_database.py`
- **Action**: CREATE
- **Implement**:
  ```python
  from sqlalchemy import event
  from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

  from app.core.config import settings

  pg_engine: AsyncEngine = create_async_engine(
      settings.pg_dsn,
      pool_pre_ping=False,
      echo=False,
  )

  @event.listens_for(pg_engine.sync_engine, "connect")
  def _set_read_only(dbapi_conn, connection_record):
      with dbapi_conn.cursor() as cur:
          cur.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
  ```
  - `pool_pre_ping=False` keeps the connection lazy — no actual DB contact at startup
  - The event listener fires only on first real connection (tested in STORY-004)
- **Validate**: `python -c "from app.core.pg_database import pg_engine; print(pg_engine)"` (no error)

### Task 4: Update requirements.txt — add psycopg

- **File**: `backend/requirements.txt`
- **Action**: UPDATE
- **Implement**: Append `psycopg[binary]>=3.1.0`
- **Validate**: `pip install -r requirements.txt`

### Task 5: Update .env.example — list all four required variables

- **File**: `backend/.env.example`
- **Action**: UPDATE
- **Implement**:
  ```
  SQLITE_URL=sqlite:///./app.db
  PG_DSN=postgresql+psycopg://user:password@localhost:5432/analytics
  OPENROUTER_API_KEY=
  ALLOWED_ORIGINS=http://localhost:5173
  APP_NAME=DB Analytics Chatbot
  APP_VERSION=0.1.0
  DEBUG=false
  LOG_LEVEL=INFO
  ```
- **Validate**: Visually confirm all four AC variables are present

### Task 6: Update main.py — import pg_database at startup

- **File**: `backend/app/main.py`
- **Action**: UPDATE
- **Implement**: Add `from app.core import pg_database  # noqa: F401` after existing core imports
- **Mirror**: `backend/app/main.py:1-9`
- **Validate**: `uvicorn app.main:app --reload` from `backend/` — server starts, `GET /health` returns `{"status": "ok"}`

---

## End-to-End Tests

- [ ] Create `backend/.env` with `SQLITE_URL=sqlite:///./app.db`, `PG_DSN=postgresql+psycopg://placeholder`, `OPENROUTER_API_KEY=test`, `ALLOWED_ORIGINS=http://localhost:5173`
- [ ] Start backend: `cd backend && uvicorn app.main:app --reload` — no import errors, server starts
- [ ] `GET /health` → `{"status": "ok"}` with HTTP 200
- [ ] `app.db` file created in `backend/` directory (SQLite auto-create)
- [ ] CORS preflight: `curl -H "Origin: http://localhost:5173" -X OPTIONS http://localhost:8000/health` → includes `Access-Control-Allow-Origin: http://localhost:5173`

---

## Validation

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
# In another terminal:
curl http://localhost:8000/health
curl -H "Origin: http://localhost:5173" -X OPTIONS http://localhost:8000/health -v
```

---

## Acceptance Criteria

(Copied from STORY-001)

- [ ] Given a `.env` file with `SQLITE_URL`, `PG_DSN`, `OPENROUTER_API_KEY`, `ALLOWED_ORIGINS`, when the backend starts, then all settings are read without error via `pydantic-settings`
- [ ] Given the backend starts, when `GET /health` is called, then it returns `{"status": "ok"}` with HTTP 200
- [ ] Given the backend starts, when SQLite engine initializes, then `app.db` is created and `Base.metadata.create_all()` runs without error
- [ ] Given the backend starts, when the PostgreSQL engine is instantiated, then no error is raised (connection is lazy)
- [ ] Given `ALLOWED_ORIGINS=http://localhost:5173`, when a CORS preflight arrives from that origin, then the response includes the correct headers
- [ ] All tasks completed
- [ ] Backend server starts without error
- [ ] Follows existing patterns from `backend/AGENTS.md`
