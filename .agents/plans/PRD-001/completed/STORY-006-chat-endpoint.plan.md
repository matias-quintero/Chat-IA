---
story: STORY-006
prd: PRD-001
slug: chat-endpoint
title: Chat service and POST /api/v1/chat endpoint
type: NEW_CAPABILITY
complexity: MEDIUM
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: Chat service and POST /api/v1/chat endpoint

## Summary

Implementar el servicio de chat y el endpoint `POST /api/v1/chat` que conecta la sesión del usuario con el agente pydantic-ai. El servicio carga el historial de mensajes de SQLite, persiste el mensaje del usuario antes de invocar al agente, llama `await agent.run(...)` con el historial, persiste la respuesta y devuelve un `ChatResponse` con `session_id`, `response` y `query_executed` (SQL extraído del último bloque ` ```sql ``` ` en la respuesta, o `null`).

## User Story

As a user
I want to send a message to the agent via the API and receive a response grounded in the database
So that the chat feature is end-to-end functional from the backend perspective

## Story Reference

- Story file: `.agents/stories/PRD-001/STORY-006-chat-endpoint.md`
- PRD: `.agents/PRDs/PRD-001-db-analytics-chatbot/PRD.md`

## Metadata

| Field | Value |
|-------|-------|
| Type | NEW_CAPABILITY |
| Complexity | MEDIUM |
| Systems Affected | backend/app/schemas, backend/app/services, backend/app/routers, backend/app/main.py, backend/tests |
| Story | STORY-006 |
| PRD | PRD-001 |
| Epic Branch | `epic/PRD-001-db-analytics-chatbot` (commit directly on this branch) |

---

## Skills In Use

| Skill | Why it applies | Tasks affected |
|-------|---------------|----------------|
| — | No skills referenced in story frontmatter | — |

---

## Patterns to Follow

### Naming

```python
# SOURCE: backend/app/services/session.py:13-20
def _get_or_404(db: DBSession, session_id: int) -> Session:
    session = repo.get_by_id(db, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session con id {session_id} no encontrada",
        )
    return session
```

### Error Handling

```python
# SOURCE: backend/app/services/session.py:3-5
from fastapi import HTTPException, status
# HTTPException con status_code y detail string — nunca stack traces en el body
```

### Tests

```python
# SOURCE: backend/tests/test_sessions_api.py:14-45
TEST_ENGINE = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)

@pytest.fixture
def client(db):
    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
```

### Agent Mock

```python
# SOURCE: backend/tests/test_agent.py:62-66
test_model = TestModel(custom_output_text="respuesta mock", call_tools=[])
with agent.override(model=test_model):
    result = await agent.run("pregunta de prueba")
```

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/schemas/chat.py` | CREATE | `ChatRequest` y `ChatResponse` schemas |
| `backend/app/services/agent.py` | CREATE | Lógica completa del chat: validación, historial, agente, persistencia |
| `backend/app/routers/chat.py` | CREATE | Endpoint `POST /chat/` |
| `backend/app/main.py` | UPDATE | Importar y registrar el nuevo router |
| `backend/tests/test_chat_api.py` | CREATE | Tests de los 5 ACs con in-memory SQLite y TestModel |

---

## Tasks

### Task 1: Create `backend/app/schemas/chat.py`

- **File**: `backend/app/schemas/chat.py`
- **Action**: CREATE
- **Implement**:
  ```python
  from pydantic import BaseModel

  class ChatRequest(BaseModel):
      session_id: int
      message: str

  class ChatResponse(BaseModel):
      session_id: int
      response: str
      query_executed: str | None
  ```
- **Mirror**: `backend/app/schemas/message.py:1-21` — misma estructura BaseModel sin `from_attributes` (no se construyen desde ORM)
- **Validate**: archivo importable sin errores

---

### Task 2: Create `backend/app/services/agent.py`

- **File**: `backend/app/services/agent.py`
- **Action**: CREATE
- **Implement**:

  Imports:
  ```python
  import logging, re, traceback
  from datetime import datetime, timezone
  from fastapi import HTTPException, status
  from sqlalchemy.orm import Session as DBSession
  from app.agent.agent import agent, build_message_history
  from app.repositories import message as message_repo
  from app.schemas.chat import ChatRequest, ChatResponse
  from app.schemas.message import MessageCreate
  from app.services.session import _get_or_404
  ```

  Helper:
  ```python
  _SQL_BLOCK_RE = re.compile(r"```sql\s*(.*?)\s*```", re.DOTALL)

  def _extract_last_sql(text: str) -> str | None:
      matches = _SQL_BLOCK_RE.findall(text)
      return matches[-1] if matches else None
  ```

  Función principal:
  ```python
  async def chat(db: DBSession, data: ChatRequest) -> ChatResponse:
      try:
          session_obj = _get_or_404(db, data.session_id)           # → 404 si no existe
          prior = message_repo.get_by_session(db, data.session_id)
          history = build_message_history(prior)
          message_repo.create(db, MessageCreate(session_id=data.session_id, role="user", content=data.message))
          result = await agent.run(user_prompt=data.message, message_history=history)
          message_repo.create(db, MessageCreate(session_id=data.session_id, role="assistant", content=result.output))
          session_obj.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
          db.commit()
          return ChatResponse(session_id=data.session_id, response=result.output, query_executed=_extract_last_sql(result.output))
      except HTTPException:
          raise
      except Exception:
          logger.error("chat error session_id=%d:\n%s", data.session_id, traceback.format_exc())
          raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="El agente no pudo procesar la solicitud.")
  ```

  Notas:
  - Mensaje de usuario persistido ANTES de llamar al agente
  - `except HTTPException: raise` antes del `except Exception` para que 404 no sea convertido en 500
  - `result.output` (no `result.data` — no existe en pydantic-ai 1.99.0)

- **Mirror**: `backend/app/services/session.py:1-41` — misma estructura de logger + imports + funciones
- **Validate**: `cd backend && python -c "from app.services.agent import chat; print('ok')"`

---

### Task 3: Create `backend/app/routers/chat.py`

- **File**: `backend/app/routers/chat.py`
- **Action**: CREATE
- **Implement**:
  ```python
  import logging
  from fastapi import APIRouter, Depends
  from sqlalchemy.orm import Session
  from app.core.database import get_db
  from app.schemas.chat import ChatRequest, ChatResponse
  from app.services import agent as svc

  logger = logging.getLogger("api.routers.chat")
  router = APIRouter(prefix="/chat", tags=["chat"])

  @router.post("/", response_model=ChatResponse)
  async def chat_endpoint(data: ChatRequest, db: Session = Depends(get_db)):
      logger.info("POST /chat session_id=%d", data.session_id)
      return await svc.chat(db, data)
  ```
- **Mirror**: `backend/app/routers/sessions.py:1-37` — misma estructura APIRouter con prefix + tags
- **Validate**: `cd backend && python -c "from app.routers.chat import router; print('ok')"`

---

### Task 4: Update `backend/app/main.py`

- **File**: `backend/app/main.py`
- **Action**: UPDATE
- **Implement**: Agregar import después de `sessions_router`:
  ```python
  from app.routers import chat as chat_router
  ```
  Agregar registro después de las dos líneas `include_router` existentes:
  ```python
  app.include_router(chat_router.router, prefix="/api/v1")
  ```
- **Mirror**: `backend/app/main.py:10-32` — mismo patrón de import + include_router
- **Validate**: `cd backend && uvicorn app.main:app --reload` (servidor arranca sin errores)

---

### Task 5: Create `backend/tests/test_chat_api.py`

- **File**: `backend/tests/test_chat_api.py`
- **Action**: CREATE
- **Implement**: Copiar exactamente las fixtures `setup_db`/`db`/`client` de `test_sessions_api.py`. No se necesita `@pytest.mark.asyncio` — `TestClient` envuelve async endpoints sincrónicamente.

  Tests:

  | Test | AC | Mecanismo |
  |------|----|-----------|
  | `test_chat_valid_session_returns_200` | AC1 | `TestModel` + verificar 2 mensajes en DB |
  | `test_chat_passes_full_history` | AC2 | 3 mensajes previos → total 5 después |
  | `test_chat_invalid_session_returns_404` | AC3 | `session_id=99999` → 404 |
  | `test_chat_agent_error_returns_500` | AC4 | `patch("app.services.agent.agent.run", AsyncMock(side_effect=RuntimeError(...)))` |
  | `test_chat_response_fields_no_sql` | AC5 | Respuesta sin bloque SQL → `query_executed=null` |
  | `test_chat_response_fields_with_sql` | AC5 | Respuesta con ` ```sql SELECT... ``` ` → `query_executed` con el SQL |

- **Mirror**: `backend/tests/test_sessions_api.py:1-126` — mismo patrón de fixtures e infraestructura
- **Validate**: `cd backend && python -m pytest tests/test_chat_api.py -v`

---

## End-to-End Tests

- [ ] `POST /api/v1/chat/` con `session_id` válido → 200 con `session_id`, `response`, `query_executed`
- [ ] `POST /api/v1/chat/` con `session_id=99999` → 404
- [ ] `GET /api/v1/sessions/{id}` después del chat → incluye los 2 mensajes nuevos
- [ ] Swagger en `http://localhost:8000/docs` → endpoint `POST /api/v1/chat/` visible bajo tag "chat"

---

## Validation

```bash
cd backend

# Tests nuevos
python -m pytest tests/test_chat_api.py -v

# Regresión completa (sin tests de integración)
python -m pytest tests/ -v -k "not integration"

# Smoke manual (requiere servidor + sesión creada previamente)
uvicorn app.main:app --reload
curl -X POST http://localhost:8000/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{"session_id": 1, "message": "cuántos clientes hay?"}'
```

---

## Acceptance Criteria

(Copiado de STORY-006)

- [ ] Given a valid `session_id` and a user message, when `POST /api/v1/chat` is called, then the user message is persisted in SQLite, the agent is invoked, and the assistant response is persisted and returned.
- [ ] Given a session with 3 prior messages, when `POST /api/v1/chat` is called, then the full message history is loaded from SQLite and passed to the agent as `message_history`.
- [ ] Given an invalid `session_id`, when `POST /api/v1/chat` is called, then HTTP 404 is returned.
- [ ] Given the agent raises an error (e.g. tool failure, LLM API error), when `POST /api/v1/chat` is called, then HTTP 500 is returned with a user-friendly error message (no stack trace in response body).
- [ ] Given the agent responds successfully, when the response is returned, then it includes `session_id`, `response` (the assistant's text), and `query_executed` (the SQL query the agent ran, if any, else `null`).
- [ ] All tasks completed
- [ ] `python -m pytest tests/ -v -k "not integration"` passes
- [ ] Backend server starts without error
- [ ] Follows existing patterns
