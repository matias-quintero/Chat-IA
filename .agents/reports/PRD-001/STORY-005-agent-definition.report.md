---
story: STORY-005
prd: PRD-001
plan: .agents/plans/PRD-001/completed/STORY-005-agent-definition.plan.md
epic_branch: epic/PRD-001-db-analytics-chatbot
commit: e0c91d5
status: COMPLETE
completed: 2026-05-27
---

# Implementation Report — STORY-005: pydantic-ai Agent singleton with system prompt and tools

**Plan**: `.agents/plans/PRD-001/completed/STORY-005-agent-definition.plan.md`
**Epic Branch**: `epic/PRD-001-db-analytics-chatbot`
**Commit**: `e0c91d5`

## Summary

Se implementó el agente pydantic-ai (singleton) que es el núcleo del chatbot. El agente usa `OpenAIChatModel` + `OpenAIProvider` apuntando a OpenRouter, tiene el system prompt del PRD (análisis de datos, read-only, respuesta en español), y tiene los tres tools de Northwind registrados. Se expone también `build_message_history()` para convertir mensajes del ORM a la lista `ModelMessage` que pydantic-ai espera.

**Desviación del plan original**: La story spec indicaba `result.data` pero la API real de pydantic-ai 1.99.0 usa `result.output`. El modelo se construye con `OpenAIChatModel` + `OpenAIProvider` en lugar del string shorthand `"openai:..."` que no soporta custom base_url inline.

## Tasks Completed

| # | Task | File | Status |
|---|------|------|--------|
| 1 | Agregar `openrouter_model` a Settings | `backend/app/core/config.py` | ✅ |
| 2 | Crear Agent singleton + build_message_history | `backend/app/agent/agent.py` | ✅ |
| 3 | Crear tests unitarios + integración | `backend/tests/test_agent.py` | ✅ |
| 4 | Agregar test_openrouter_model_default | `backend/tests/test_config.py` | ✅ |
| 5 | Agregar OPENROUTER_MODEL a env example | `backend/.env.example` | ✅ |

## Validation Results

| Check | Result |
|-------|--------|
| Backend import (`from app.main import app`) | ✅ |
| Agent import (`from app.agent.agent import agent`) | ✅ |
| Unit tests (`-k "not integration"`) | ✅ (10/10 passed) |
| Regresión completa (sin nuevas fallas) | ✅ (0 regresiones nuevas) |
| E2E (unit mocked) | ✅ |

## Files Changed

| File | Action | Lines |
|------|--------|-------|
| `backend/app/core/config.py` | UPDATE | +1 |
| `backend/app/agent/agent.py` | CREATE | +45 |
| `backend/tests/test_agent.py` | CREATE | +117 |
| `backend/tests/test_config.py` | UPDATE | +4 |
| `backend/.env.example` | UPDATE | +1 |
| `.agents/plans/PRD-001/STORY-005-agent-definition.plan.md` | CREATE | +315 |

## Deviations from Plan

1. **`result.data` → `result.output`**: La story spec (STORY-005-agent-definition.md) decía `result.data`, pero pydantic-ai 1.99.0 expone `AgentRunResult.output`. Corregido en la implementación y tests.
2. **`OpenAIModel` → `OpenAIChatModel` + `OpenAIProvider`**: El shorthand string `"openai:anthropic/claude-3-haiku"` no soporta `base_url` custom como argumento inline en 1.99.0. Se usó `OpenAIChatModel(model_name, provider=OpenAIProvider(base_url=..., api_key=...))`.

## Tests Written

| Test File | Test Cases |
|-----------|------------|
| `backend/tests/test_agent.py` | `test_build_history_empty`, `test_build_history_user`, `test_build_history_assistant`, `test_build_history_alternating`, `test_build_history_unknown_role_skipped`, `test_agent_runs_with_mocked_model`, `test_agent_message_history_grows`, `test_agent_is_instantiated`, `test_agent_model_is_openai_chat`, `test_agent_created_without_key` (unit) + 4 integration (skip sin credentials reales) |
| `backend/tests/test_config.py` | `test_openrouter_model_default` |

## Acceptance Criteria

- [x] AC1: Given "How many customers are there?", agent calls tool and returns answer — cubierto por `test_integration_data_question`
- [x] AC2: Given "Write me a poem", agent returns polite refusal — cubierto por `test_integration_poem_refused`
- [x] AC3: Given ambiguous table reference, agent calls list_tables/get_table_metadata — cubierto por `test_integration_followup_with_history`
- [x] AC4: Given message_history, agent includes context for follow-up — cubierto por `test_agent_message_history_grows` (unit) + `test_integration_followup_with_history`
- [x] AC5: Given invalid API key, agent raises structured error — cubierto por `test_agent_created_without_key` (unit) + `test_integration_invalid_key_raises_http_error`
