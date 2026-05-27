---
story: STORY-002
prd: PRD-001
slug: session-message-models
title: Session and Message SQLAlchemy models + repositories
type: NEW_CAPABILITY
complexity: LOW
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: Session and Message SQLAlchemy models + repositories

## Summary

STORY-002 builds the persistence layer that all chat features depend on: ORM models for `Session` and `Message`, Pydantic schemas, and repository functions for CRUD access. Six new files are created (2 models, 2 schemas, 2 repositories) and `main.py` is updated so `Base.metadata.create_all()` discovers the new tables. No services or routers are introduced — this is the pure data layer. All 5 acceptance criteria are covered by a pytest test file using an in-memory SQLite database.

## User Story

As a developer,
I want ORM models and repository functions for `Session` and `Message` in SQLite,
So that session persistence is available for the API layer (STORY-003).

## Story Reference

- Story file: `.agents/stories/PRD-001/STORY-002-session-message-models.md`
- PRD: `.agents/PRDs/PRD-001-db-analytics-chatbot/PRD.md`

## Metadata

| Field | Value |
|-------|-------|
| Type | NEW_CAPABILITY |
| Complexity | LOW |
| Systems Affected | backend/app/models, backend/app/schemas, backend/app/repositories, backend/app/main.py, backend/tests |
| Story | STORY-002 |
| PRD | PRD-001 |
| Epic Branch | `epic/PRD-001-db-analytics-chatbot` (commit directly on this branch) |

---

## Skills In Use

*(No skills listed in story frontmatter; no domain-specific skills apply.)*

---

## Patterns to Follow

### Model Pattern
```python
# SOURCE: backend/app/models/pais.py:1-13
from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Pais(Base):
    __tablename__ = "paises"
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
```

### Schema Pattern
```python
# SOURCE: backend/app/schemas/pais.py:64-67 + backend/AGENTS.md:88-107
class ResourceBase(BaseModel):
    name: str

class ResourceCreate(ResourceBase):
    pass

class ResourceRead(ResourceBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
```

### Repository Pattern
```python
# SOURCE: backend/app/repositories/pais.py:7-28
def get(db: Session, pais_id: int) -> Pais | None:
    return db.get(Pais, pais_id)

def create(db: Session, data: PaisCreate) -> Pais:
    pais = Pais(**data.model_dump())
    db.add(pais)
    db.commit()
    db.refresh(pais)
    return pais
```

### Main.py side-effect import pattern
```python
# SOURCE: backend/app/main.py:7
from app.core import pg_database  # noqa: F401
```

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/models/session.py` | CREATE | Session ORM model with timestamps and messages relationship |
| `backend/app/models/message.py` | CREATE | Message ORM model with FK → sessions.id (CASCADE) |
| `backend/app/schemas/message.py` | CREATE | MessageBase, MessageCreate, MessageRead |
| `backend/app/schemas/session.py` | CREATE | SessionBase, SessionCreate, SessionRead (nested MessageRead) |
| `backend/app/repositories/message.py` | CREATE | get_by_session(), create() |
| `backend/app/repositories/session.py` | CREATE | get_all(), get_by_id(), create(), delete() |
| `backend/app/main.py` | UPDATE | Add two model imports so create_all() discovers Session + Message tables |
| `backend/tests/test_session_message_repos.py` | CREATE | pytest tests covering all 5 acceptance criteria |

---

## Tasks

Execute in order. Each task is atomic and verifiable.

### Task 1: Create `backend/app/models/session.py`

- **File**: `backend/app/models/session.py`
- **Action**: CREATE
- **Implement**:
```python
from datetime import datetime

from sqlalchemy import String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="session", cascade="all, delete-orphan"
    )
```
- **Notes**:
  - `Mapped[str | None]` with `nullable=True` handles the optional name field
  - `server_default=func.now()` uses DB-side timestamp (as specified in story)
  - `onupdate=func.now()` — SQLAlchemy handles this at ORM level on UPDATE statements (SQLite compatible)
  - `relationship` uses string `"Message"` forward reference; resolved lazily by SQLAlchemy

---

### Task 2: Create `backend/app/models/message.py`

- **File**: `backend/app/models/message.py`
- **Action**: CREATE
- **Implement**:
```python
from datetime import datetime

from sqlalchemy import ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    session: Mapped["Session"] = relationship("Session", back_populates="messages")
```
- **Notes**:
  - `ForeignKey("sessions.id", ondelete="CASCADE")` adds DB-level `ON DELETE CASCADE` constraint
  - `index=True` on `session_id` is essential for `get_by_session()` query performance
  - `Text` type for `content` — chat messages can be long

---

### Task 3: Create `backend/app/schemas/message.py`

- **File**: `backend/app/schemas/message.py`
- **Action**: CREATE
- **Implement**:
```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MessageBase(BaseModel):
    role: str
    content: str


class MessageCreate(MessageBase):
    session_id: int


class MessageRead(MessageBase):
    id: int
    session_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
```
- **Notes**: Must be created before `schemas/session.py` to avoid circular imports

---

### Task 4: Create `backend/app/schemas/session.py`

- **File**: `backend/app/schemas/session.py`
- **Action**: CREATE
- **Implement**:
```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.message import MessageRead


class SessionBase(BaseModel):
    name: str | None = None


class SessionCreate(SessionBase):
    pass


class SessionRead(SessionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    messages: list[MessageRead] = []

    model_config = ConfigDict(from_attributes=True)
```
- **Notes**:
  - `messages: list[MessageRead] = []` — default empty list so list endpoint (no messages loaded) serializes cleanly
  - `from_attributes=True` on `SessionRead` only — Base and Create are input-only schemas

---

### Task 5: Create `backend/app/repositories/message.py`

- **File**: `backend/app/repositories/message.py`
- **Action**: CREATE
- **Implement**:
```python
from sqlalchemy.orm import Session as DBSession

from app.models.message import Message
from app.schemas.message import MessageCreate


def get_by_session(db: DBSession, session_id: int) -> list[Message]:
    return (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def create(db: DBSession, data: MessageCreate) -> Message:
    message = Message(**data.model_dump())
    db.add(message)
    db.commit()
    db.refresh(message)
    return message
```
- **Notes**: `Session as DBSession` alias is mandatory — avoids collision with `Session` ORM model name

---

### Task 6: Create `backend/app/repositories/session.py`

- **File**: `backend/app/repositories/session.py`
- **Action**: CREATE
- **Implement**:
```python
from sqlalchemy.orm import Session as DBSession

from app.models.session import Session
from app.schemas.session import SessionCreate


def get_all(db: DBSession) -> list[Session]:
    return db.query(Session).order_by(Session.updated_at.desc()).all()


def get_by_id(db: DBSession, session_id: int) -> Session | None:
    return db.get(Session, session_id)


def create(db: DBSession, data: SessionCreate) -> Session:
    session = Session(**data.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def delete(db: DBSession, session: Session) -> None:
    db.delete(session)
    db.commit()
```
- **Notes**:
  - `get_all()` ordered by `updated_at DESC` (most recently active first)
  - `get_by_id()` uses `db.get()` (identity map, mirrors `pais` repo) — returns `None` naturally on miss
  - `delete()` accepts the already-fetched object; service layer handles `get_or_404` (STORY-003)

---

### Task 7: Update `backend/app/main.py`

- **File**: `backend/app/main.py`
- **Action**: UPDATE
- **Implement**: Add after existing imports, before `Base.metadata.create_all(bind=engine)`:
```python
from app.models.session import Session  # noqa: F401
from app.models.message import Message  # noqa: F401
```
- **Mirror**: `backend/app/main.py:7` — existing `from app.core import pg_database  # noqa: F401` pattern
- **Why**: Without these imports, `Base.metadata.create_all()` never sees the new tables
- **Validate**: `uvicorn app.main:app --reload` starts without error; `sqlite3 app.db ".tables"` shows `sessions` and `messages`

---

### Task 8: Create `backend/tests/test_session_message_repos.py`

- **File**: `backend/tests/test_session_message_repos.py`
- **Action**: CREATE
- **Implement**:
```python
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.session import Session  # noqa: F401 — registers table
from app.models.message import Message  # noqa: F401 — registers table
from app.schemas.session import SessionCreate
from app.schemas.message import MessageCreate
from app.repositories import session as session_repo
from app.repositories import message as message_repo

TEST_ENGINE = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_sessions_table_exists():
    inspector = inspect(TEST_ENGINE)
    assert "sessions" in inspector.get_table_names()


def test_messages_table_exists():
    inspector = inspect(TEST_ENGINE)
    assert "messages" in inspector.get_table_names()


def test_sessions_columns():
    inspector = inspect(TEST_ENGINE)
    cols = {c["name"] for c in inspector.get_columns("sessions")}
    assert {"id", "name", "created_at", "updated_at"}.issubset(cols)


def test_messages_columns():
    inspector = inspect(TEST_ENGINE)
    cols = {c["name"] for c in inspector.get_columns("messages")}
    assert {"id", "session_id", "role", "content", "created_at"}.issubset(cols)


def test_create_and_get_session_by_id(db):
    created = session_repo.create(db, SessionCreate(name="Test Session"))
    assert created.id is not None
    assert created.name == "Test Session"
    assert created.created_at is not None
    fetched = session_repo.get_by_id(db, created.id)
    assert fetched is not None
    assert fetched.name == "Test Session"


def test_create_session_without_name(db):
    created = session_repo.create(db, SessionCreate())
    assert created.name is None


def test_create_message_linked_to_session(db):
    session = session_repo.create(db, SessionCreate(name="chat"))
    msg = message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="Hello"))
    assert msg.id is not None
    assert msg.session_id == session.id
    assert msg.role == "user"


def test_get_by_id_nonexistent_returns_none(db):
    assert session_repo.get_by_id(db, 99999) is None


def test_delete_session_cascades_messages(db):
    session = session_repo.create(db, SessionCreate(name="to delete"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="hi"))
    message_repo.create(db, MessageCreate(session_id=session.id, role="assistant", content="hello"))
    assert len(message_repo.get_by_session(db, session.id)) == 2
    session_repo.delete(db, session)
    assert len(message_repo.get_by_session(db, session.id)) == 0


def test_get_by_session_ordered_asc(db):
    session = session_repo.create(db, SessionCreate())
    m1 = message_repo.create(db, MessageCreate(session_id=session.id, role="user", content="first"))
    m2 = message_repo.create(db, MessageCreate(session_id=session.id, role="assistant", content="second"))
    messages = message_repo.get_by_session(db, session.id)
    assert messages[0].id == m1.id
    assert messages[1].id == m2.id
```

---

## End-to-End Tests

- [ ] `cd backend && uvicorn app.main:app --reload` — server starts without errors
- [ ] `GET /health` → `{"status": "ok"}` (HTTP 200)
- [ ] `sqlite3 app.db ".tables"` → output includes `sessions` and `messages`
- [ ] `sqlite3 app.db ".schema sessions"` → shows `id`, `name`, `created_at`, `updated_at` columns
- [ ] `sqlite3 app.db ".schema messages"` → shows `session_id REFERENCES sessions (id) ON DELETE CASCADE`
- [ ] `cd backend && pytest tests/test_session_message_repos.py -v` → all tests pass

---

## Validation

```bash
cd backend
uvicorn app.main:app --reload
# In another terminal:
curl http://localhost:8000/health
sqlite3 app.db ".tables"
pytest tests/test_session_message_repos.py -v
```

---

## Acceptance Criteria

(Copied from STORY-002)

- [ ] Given the backend starts, when `Base.metadata.create_all()` runs, then tables `sessions` and `messages` are created in `app.db` with all columns and constraints
- [ ] Given a `Session` is created via the repository, when queried by ID, then it returns the correct record including `name`, `created_at`, `updated_at`
- [ ] Given a `Message` is created with `role="user"` and valid `session_id`, when queried, then it is returned linked to its session
- [ ] Given a non-existent session ID, when `get_by_id()` is called, then it returns `None` (no HTTPException raised at repo layer)
- [ ] Given a session is deleted, when the messages repository is queried for that `session_id`, then no messages are returned (cascade delete)
- [ ] All tasks completed
- [ ] Backend server starts without error
- [ ] Follows existing patterns from `backend/AGENTS.md`
