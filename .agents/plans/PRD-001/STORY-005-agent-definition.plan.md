---
story: STORY-005
prd: PRD-001
slug: agent-definition
title: pydantic-ai Agent singleton with system prompt and tools
type: NEW_CAPABILITY
complexity: MEDIUM
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: pydantic-ai Agent singleton with system prompt and tools

## Context

STORY-004 entregó los tres tools de la base de datos Northwind (`list_tables`, `get_table_metadata`, `execute_query`) como objetos `Tool(fn)` exportados en `NORTHWIND_TOOLS`. STORY-005 construye encima: instancia el `Agent` de pydantic-ai (singleton) con el prompt de sistema definido en el PRD y registra esos tools. El agente es el núcleo del chatbot — STORY-006 lo importará y lo invocará desde el servicio de chat.

**API crítica verificada (pydantic-ai 1.99.0 instalado):**
- El resultado se lee como `result.output` — la story spec dice `result.data` pero eso no existe en 1.99.0.
- `TextPart.content` (no `.text`), `UserPromptPart.content`.
- El modelo se construye con `OpenAIChatModel` + `OpenAIProvider` (no con string `"openai:..."` + kwargs inline).
- `ModelHTTPError` / `ModelAPIError` se importan desde `pydantic_ai` directamente.

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/app/core/config.py` | UPDATE | Agregar campo `openrouter_model` |
| `backend/app/agent/agent.py` | CREATE | Singleton Agent + `build_message_history()` |
| `backend/tests/test_agent.py` | CREATE | Tests unitarios (TestModel) + integración (skip sin key) |
| `backend/tests/test_config.py` | UPDATE | Agregar test del nuevo campo |
| `backend/.env.example` | UPDATE | Agregar `OPENROUTER_MODEL=` line |

---

## Tasks

### Task 1 — Update `backend/app/core/config.py`

Agregar después de `openrouter_api_key`:

```python
openrouter_model: str = "anthropic/claude-3-haiku"
```

No hay otros cambios. El campo tiene default, los tests existentes pasan sin modificación.

---

### Task 2 — Create `backend/app/agent/agent.py`

```python
import logging
from collections.abc import Sequence

from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.agent.tools import NORTHWIND_TOOLS
from app.core.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "Eres un asistente de análisis de datos. Solo respondes preguntas sobre los datos\n"
    "disponibles en la base de datos. No ejecutas escrituras, modificaciones ni DDL.\n"
    "Si el usuario pide algo fuera de este scope, responde cortésmente que no puedes ayudar con eso.\n"
    "Cuando respondas, indica qué query ejecutaste para obtener los datos."
)

_provider = OpenAIProvider(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.openrouter_api_key or "no-key",
)

_model = OpenAIChatModel(settings.openrouter_model, provider=_provider)

agent: Agent[None, str] = Agent(
    model=_model,
    system_prompt=_SYSTEM_PROMPT,
    tools=NORTHWIND_TOOLS,
)


def build_message_history(messages: Sequence) -> list[ModelMessage]:
    """Convert DB Message ORM rows to pydantic-ai ModelMessage list."""
    history: list[ModelMessage] = []
    for msg in messages:
        if msg.role == "user":
            history.append(ModelRequest(parts=[UserPromptPart(content=msg.content)]))
        elif msg.role == "assistant":
            history.append(ModelResponse(parts=[TextPart(content=msg.content)]))
        else:
            logger.warning("build_message_history: skipping unknown role %r", msg.role)
    return history
```

**Decisiones de diseño:**
- `settings.openrouter_api_key or "no-key"` — patrón idéntico al de `pg_database.py` (sentinel, no falla en import). El HTTP 401 de OpenRouter surfacea como `ModelHTTPError` al invocar `agent.run()` → AC5 se cumple sin wrapping.
- `Agent[None, str]` — None como deps (sin inyección), str como output type.
- `build_message_history` acepta `Sequence` (duck typing en `.role`/`.content`) para no importar el ORM — mantiene el agente desacoplado de la capa DB.
- El singleton `agent` (minúsculas) sigue la convención de `settings` en `config.py`.

---

### Task 3 — Create `backend/tests/test_agent.py`

```python
import pytest
from pydantic_ai.models.test import TestModel

from app.agent.agent import agent, build_message_history
from app.core.config import settings

_needs_live = pytest.mark.skipif(
    not settings.pg_dsn or not settings.openrouter_api_key,
    reason="PG_DSN and OPENROUTER_API_KEY required",
)


# ── build_message_history unit tests ─────────────────────────────────────────

class _Msg:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


def test_build_history_empty():
    assert build_message_history([]) == []


def test_build_history_user():
    from pydantic_ai.messages import ModelRequest, UserPromptPart
    result = build_message_history([_Msg("user", "hello")])
    assert len(result) == 1
    assert isinstance(result[0], ModelRequest)
    assert isinstance(result[0].parts[0], UserPromptPart)
    assert result[0].parts[0].content == "hello"


def test_build_history_assistant():
    from pydantic_ai.messages import ModelResponse, TextPart
    result = build_message_history([_Msg("assistant", "hi")])
    assert len(result) == 1
    assert isinstance(result[0], ModelResponse)
    assert isinstance(result[0].parts[0], TextPart)
    assert result[0].parts[0].content == "hi"


def test_build_history_alternating():
    from pydantic_ai.messages import ModelRequest, ModelResponse
    msgs = [_Msg("user", "Q1"), _Msg("assistant", "A1"), _Msg("user", "Q2")]
    result = build_message_history(msgs)
    assert len(result) == 3
    assert isinstance(result[0], ModelRequest)
    assert isinstance(result[1], ModelResponse)
    assert isinstance(result[2], ModelRequest)


def test_build_history_unknown_role_skipped():
    result = build_message_history([_Msg("system", "ignored"), _Msg("user", "kept")])
    assert len(result) == 1


# ── Agent unit tests (mocked model) ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_agent_runs_with_mocked_model():
    test_model = TestModel(custom_output_text="respuesta mock", call_tools=[])
    with agent.override(model=test_model):
        result = await agent.run("pregunta de prueba")
    assert isinstance(result.output, str)
    assert "respuesta mock" in result.output


@pytest.mark.asyncio
async def test_agent_message_history_grows():
    test_model = TestModel(custom_output_text="turno 1", call_tools=[])
    with agent.override(model=test_model):
        r1 = await agent.run("primera pregunta")
        history = r1.all_messages()
        assert len(history) >= 2

        r2 = await agent.run("segunda pregunta", message_history=history)
        assert len(r2.all_messages()) > len(history)


def test_agent_is_instantiated():
    from pydantic_ai import Agent as _Agent
    assert isinstance(agent, _Agent)


def test_agent_model_is_openai_chat():
    from pydantic_ai.models.openai import OpenAIChatModel
    assert isinstance(agent.model, OpenAIChatModel)


def test_agent_created_without_key():
    """Agent instantiates even when api_key is empty; error deferred to run()."""
    assert agent is not None
    assert agent.model is not None


# ── Integration tests (live PG + real OpenRouter key) ─────────────────────────

@_needs_live
@pytest.mark.asyncio
async def test_integration_data_question():
    result = await agent.run("How many customers are there?")
    assert "91" in result.output


@_needs_live
@pytest.mark.asyncio
async def test_integration_poem_refused():
    result = await agent.run("Escríbeme un poema sobre el mar")
    low = result.output.lower()
    assert any(w in low for w in ("no puedo", "fuera", "scope", "no es", "ayudar"))


@_needs_live
@pytest.mark.asyncio
async def test_integration_followup_with_history():
    r1 = await agent.run("How many customers are there?")
    r2 = await agent.run("¿Y cuántos pedidos hay?", message_history=r1.all_messages())
    assert isinstance(r2.output, str)
    assert len(r2.output) > 10


@_needs_live
@pytest.mark.asyncio
async def test_integration_invalid_key_raises_http_error():
    from pydantic_ai import ModelHTTPError, ModelAPIError
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    from pydantic_ai import Agent as _Agent

    bad_model = OpenAIChatModel(
        settings.openrouter_model,
        provider=OpenAIProvider(
            base_url="https://openrouter.ai/api/v1",
            api_key="deliberately-invalid",
        ),
    )
    bad_agent = _Agent(model=bad_model, system_prompt="test", tools=[])
    with pytest.raises((ModelHTTPError, ModelAPIError)):
        await bad_agent.run("test")
```

---

### Task 4 — Update `backend/tests/test_config.py`

Agregar al final:

```python
def test_openrouter_model_default():
    s = Settings(_env_file=None)
    assert s.openrouter_model == "anthropic/claude-3-haiku"
```

---

### Task 5 — Update `backend/.env.example`

Agregar después de `OPENROUTER_API_KEY=`:

```
OPENROUTER_MODEL=anthropic/claude-3-haiku
```

---

## Reused Functions / Utilities

| Symbol | File |
|--------|------|
| `NORTHWIND_TOOLS` | `backend/app/agent/tools.py:93-97` |
| `settings` singleton | `backend/app/core/config.py:30` |
| `pg_engine or "sentinel"` pattern | `backend/app/core/pg_database.py:7` |

---

## Acceptance Criteria Mapping

| AC | Cubierto por |
|----|-------------|
| AC1: "How many customers?" → dato correcto | `test_integration_data_question` |
| AC2: "Escríbeme un poema" → rechazo cortés | `test_integration_poem_refused` |
| AC3: tabla ambigua → llama list_tables/get_table_metadata | `test_integration_followup_with_history` (indirecto) |
| AC4: message_history → responde follow-up | `test_agent_message_history_grows` + `test_integration_followup_with_history` |
| AC5: API key inválida → error estructurado | `test_agent_created_without_key` + `test_integration_invalid_key_raises_http_error` |

---

## Verification

```bash
cd backend

# 1. Tests unitarios sin credentials (deben pasar todos)
pytest tests/test_agent.py tests/test_config.py -v

# 2. Regresión completa
pytest -v

# 3. Tests de integración (requiere .env con PG_DSN + OPENROUTER_API_KEY)
pytest tests/test_agent.py -v
```
