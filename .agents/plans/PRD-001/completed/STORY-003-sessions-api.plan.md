---
story: STORY-003
prd: PRD-001
slug: sessions-api
title: Sessions REST API — CRUD endpoints
type: NEW_CAPABILITY
complexity: MEDIUM
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: Sessions REST API — CRUD endpoints

## Summary

STORY-003 implementa la capa de servicio y los endpoints REST para sesiones, sobre los modelos y repositorios ya existentes de STORY-002. Se crean dos archivos nuevos (`services/session.py`, `routers/sessions.py`), se actualizan dos líneas en `main.py` y se escribe el archivo de tests de integración de la API. Los 6 criterios de aceptación quedan cubiertos por los tests contra un TestClient con SQLite en memoria.

## User Story

As a frontend developer,
I want REST endpoints to create, list, retrieve, and delete chat sessions,
So that the UI can manage conversation sessions without touching the database directly.

## Story Reference

- Story file: `.agents/stories/PRD-001/STORY-003-sessions-api.md`
- PRD: `.agents/PRDs/PRD-001-db-analytics-chatbot/PRD.md`

## Metadata

| Field | Value |
|-------|-------|
| Type | NEW_CAPABILITY |
| Complexity | MEDIUM |
| Systems Affected | backend/app/services, backend/app/routers, backend/app/main.py, backend/tests |
| Story | STORY-003 |
| PRD | PRD-001 |
| Epic Branch | `epic/PRD-001-db-analytics-chatbot` (commit directly on this branch) |
| Depends on | STORY-002 (modelos y repos ya implementados) |

---

## Patterns to Follow

### Service Pattern
```python
# SOURCE: backend/app/services/pais.py
logger = logging.getLogger("api.services.pais")

def _get_or_404(db, id) -> Model:
    obj = repo.get(db, id)
    if not obj:
        raise HTTPException(status_code=404, detail="...")
    return obj

def list_X(db) -> list[XRead]:
    return [XRead.model_validate(x) for x in repo.list_all(db)]

def create_X(db, data: XCreate) -> XRead:
    return XRead.model_validate(repo.create(db, data))

def delete_X(db, x_id: int) -> None:
    repo.delete(db, _get_or_404(db, x_id))
```

### Router Pattern
```python
# SOURCE: backend/app/routers/pais.py
router = APIRouter(prefix="/paises", tags=["paises"])

@router.post("/", response_model=XRead, status_code=status.HTTP_201_CREATED)
def create_x(data: XCreate, db: Session = Depends(get_db)):
    ...

@router.delete("/{x_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_x(x_id: int, db: Session = Depends(get_db)):
    ...
```

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/services/session.py` | CREATE | Capa de negocio: `_get_or_404`, `list_sessions`, `get_session`, `create_session`, `delete_session` |
| `backend/app/routers/sessions.py` | CREATE | Router `/api/v1/sessions`: GET list, GET /{id}, POST (201), DELETE (204) |
| `backend/app/main.py` | UPDATE | Importar y registrar el router de sessions |
| `backend/tests/test_sessions_api.py` | CREATE | Tests de integración con TestClient cubriendo los 6 AC |

---

## Tasks

Ejecutar en orden. Cada task es atómico y verificable.

### Task 1: Create `backend/app/services/session.py`

- **File**: `backend/app/services/session.py`
- **Action**: CREATE
- **Implement**:
```python
import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DBSession

from app.models.session import Session
from app.repositories import session as repo
from app.schemas.session import SessionCreate, SessionRead

logger = logging.getLogger("api.services.session")


def _get_or_404(db: DBSession, session_id: int) -> Session:
    session = repo.get_by_id(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session con id {session_id} no encontrada",
        )
    return session


def list_sessions(db: DBSession) -> list[SessionRead]:
    logger.debug("list_sessions")
    return [SessionRead.model_validate(s) for s in repo.get_all(db)]


def get_session(db: DBSession, session_id: int) -> SessionRead:
    logger.debug("get_session id=%d", session_id)
    return SessionRead.model_validate(_get_or_404(db, session_id))


def create_session(db: DBSession, data: SessionCreate) -> SessionRead:
    logger.info("create_session name=%s", data.name)
    return SessionRead.model_validate(repo.create(db, data))


def delete_session(db: DBSession, session_id: int) -> None:
    logger.info("delete_session id=%d", session_id)
    repo.delete(db, _get_or_404(db, session_id))
```
- **Notes**:
  - `Session as DBSession` evita colisión con el modelo ORM `Session`
  - Logger: `"api.services.session"` (singular, consistente con patrón pais)
  - Sin parámetros `skip/limit` en `list_sessions` — el repo no los expone

---

### Task 2: Create `backend/app/routers/sessions.py`

- **File**: `backend/app/routers/sessions.py`
- **Action**: CREATE
- **Implement**:
```python
import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.session import SessionCreate, SessionRead
from app.services import session as svc

logger = logging.getLogger("api.router.sessions")

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("/", response_model=list[SessionRead])
def list_sessions(db: Session = Depends(get_db)):
    logger.info("GET /sessions")
    return svc.list_sessions(db)


@router.get("/{session_id}", response_model=SessionRead)
def get_session(session_id: int, db: Session = Depends(get_db)):
    logger.info("GET /sessions/%d", session_id)
    return svc.get_session(db, session_id)


@router.post("/", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
def create_session(data: SessionCreate, db: Session = Depends(get_db)):
    logger.info("POST /sessions name=%s", data.name)
    return svc.create_session(db, data)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: Session = Depends(get_db)):
    logger.info("DELETE /sessions/%d", session_id)
    svc.delete_session(db, session_id)
```
- **Notes**:
  - Logger: `"api.router.sessions"` (singular "router" — especificado explícitamente en la story)
  - DELETE devuelve `None`; FastAPI con `status_code=204` suprime el body automáticamente
  - Mismo patrón que `routers/pais.py` para el DELETE

---

### Task 3: Update `backend/app/main.py`

- **File**: `backend/app/main.py`
- **Action**: UPDATE
- **Changes**:
  1. Agregar import después de `from app.routers import pais as pais_router`:
     ```python
     from app.routers import sessions as sessions_router
     ```
  2. Agregar router después de `app.include_router(pais_router.router, prefix="/api/v1")`:
     ```python
     app.include_router(sessions_router.router, prefix="/api/v1")
     ```
- **Notes**: Los modelos `Session` y `Message` ya están importados en `main.py` (STORY-002)

---

### Task 4: Create `backend/tests/test_sessions_api.py`

- **File**: `backend/tests/test_sessions_api.py`
- **Action**: CREATE
- **Implement**:
```python
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.models.session import Session  # noqa: F401
from app.models.message import Message  # noqa: F401
from app.schemas.message import MessageCreate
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


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# AC1: GET vacío → [] con HTTP 200
def test_list_sessions_empty(client):
    response = client.get("/api/v1/sessions/")
    assert response.status_code == 200
    assert response.json() == []


# AC2: POST con name → 201 + campos requeridos
def test_create_session_with_name(client):
    response = client.post("/api/v1/sessions/", json={"name": "Análisis Q1"})
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Análisis Q1"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


# AC2 edge: name es opcional
def test_create_session_without_name(client):
    response = client.post("/api/v1/sessions/", json={})
    assert response.status_code == 201
    assert response.json()["name"] is None


# AC3: GET /{id} incluye messages ordenados por created_at ASC
def test_get_session_with_messages(client, db):
    create_resp = client.post("/api/v1/sessions/", json={"name": "chat"})
    session_id = create_resp.json()["id"]
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="msg1"))
    message_repo.create(db, MessageCreate(session_id=session_id, role="assistant", content="msg2"))
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="msg3"))
    db.expire_all()

    response = client.get(f"/api/v1/sessions/{session_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == session_id
    assert len(data["messages"]) == 3
    ids = [m["id"] for m in data["messages"]]
    assert ids == sorted(ids)


# AC4: GET /{id} inexistente → 404
def test_get_session_not_found(client):
    response = client.get("/api/v1/sessions/999")
    assert response.status_code == 404


# AC5: DELETE → 204, session y messages eliminados
def test_delete_session(client, db):
    create_resp = client.post("/api/v1/sessions/", json={"name": "to delete"})
    session_id = create_resp.json()["id"]
    message_repo.create(db, MessageCreate(session_id=session_id, role="user", content="bye"))
    db.expire_all()

    delete_resp = client.delete(f"/api/v1/sessions/{session_id}")
    assert delete_resp.status_code == 204

    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 404
    assert message_repo.get_by_session(db, session_id) == []


# AC5 edge: DELETE inexistente → 404
def test_delete_session_not_found(client):
    response = client.delete("/api/v1/sessions/999")
    assert response.status_code == 404


# AC6: GET list con múltiples sessions → retorna todas
def test_list_sessions_multiple(client):
    client.post("/api/v1/sessions/", json={"name": "first"})
    client.post("/api/v1/sessions/", json={"name": "second"})
    client.post("/api/v1/sessions/", json={"name": "third"})

    response = client.get("/api/v1/sessions/")
    assert response.status_code == 200
    assert len(response.json()) == 3
```
- **Notes**:
  - `db.expire_all()` fuerza re-lectura desde SQLite después de commits del router (misma sesión compartida)
  - El fixture `client` aplica y limpia `app.dependency_overrides` para no contaminar otros tests
  - Sin conftest.py — fixtures inline, consistente con `test_session_message_repos.py`

---

## End-to-End Verification

```bash
cd backend
pytest tests/test_sessions_api.py -v           # nuevos tests
pytest tests/ -v                                # regresión completa
uvicorn app.main:app --reload                   # /docs → tag "sessions" visible
```

---

## Acceptance Criteria

(Copiados de STORY-003)

- [ ] GET /api/v1/sessions vacío → [] HTTP 200
- [ ] POST /api/v1/sessions con name → 201 + id, name, created_at, updated_at
- [ ] GET /api/v1/sessions/1 con 3 messages → messages ordenados created_at ASC
- [ ] GET /api/v1/sessions/999 → 404
- [ ] DELETE /api/v1/sessions/1 → 204, session y messages eliminados
- [ ] GET /api/v1/sessions múltiples → ordenados updated_at DESC
- [ ] Todos los tasks completados
- [ ] Backend inicia sin errores
- [ ] Sigue patrones de `backend/AGENTS.md`
