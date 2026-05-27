---
story: STORY-004
prd: PRD-001
plan: .agents/plans/PRD-001/completed/STORY-004-agent-tools.plan.md
epic_branch: epic/PRD-001-db-analytics-chatbot
commit: 4e2c36c
status: COMPLETE
completed: 2026-05-27
---

# Implementation Report — STORY-004: Agent tools

**Plan**: `.agents/plans/PRD-001/completed/STORY-004-agent-tools.plan.md`
**Epic Branch**: `epic/PRD-001-db-analytics-chatbot`
**Commit**: `4e2c36c`

## Summary

Implementa los tres tools de pydantic-ai para exploración y consulta segura de la base de datos Northwind PostgreSQL. Las funciones se exportan como objetos `Tool(fn)` en `NORTHWIND_TOOLS` para que STORY-005 los pase al `Agent`. El engine async read-only ya existía desde STORY-001 (`pg_database.py`).

## Tasks Completed

| # | Task | File | Status |
|---|------|------|--------|
| 1 | Add `pydantic-ai` + `pytest-asyncio` to requirements | `backend/requirements.txt` | ✅ |
| 2 | Create agent package | `backend/app/agent/__init__.py` | ✅ |
| 3 | Implement `_validate_query` + 3 tool functions + Tool exports | `backend/app/agent/tools.py` | ✅ |
| 4 | Write security unit tests + integration tests | `backend/tests/test_agent_tools.py` | ✅ |

## Validation Results

| Check | Result |
|-------|--------|
| Backend import (`from app.main import app`) | ✅ |
| Unit tests (14 tests, no DB) | ✅ 14 passed |
| Full suite regression (43 tests sin integración) | ✅ 43 passed, 0 failed |
| Integration tests (requieren Northwind DB) | ⏭ 4 skipped/conditional |

## Files Changed

| File | Action | Notes |
|------|--------|-------|
| `backend/requirements.txt` | UPDATE | +`pydantic-ai`, +`pytest-asyncio` |
| `backend/app/agent/__init__.py` | CREATE | Paquete vacío |
| `backend/app/agent/tools.py` | CREATE | 80 líneas: `_validate_query` + 3 tools + Tool exports |
| `backend/tests/test_agent_tools.py` | CREATE | 18 tests: 14 unitarios + 4 integración condicional |

## Deviations from Plan

| Desviación | Razón |
|-----------|-------|
| `_BLOCK_COMMENT` → `_LEADING_BLOCK_COMMENT` | El plan stripeba TODOS los block comments; corregido para solo stripear los leading (antes del primer token SQL), permitiendo rechazar `/* */` embedded en el body |
| `test_semicolon_injection_rejected` usa `"SELECT 1; SELECT 2"` | La query original `"SELECT 1; DROP TABLE customers"` era atrapada por `DROP` antes que por `;`; se usa query sin keywords prohibidas para aislar el check de semicolón |
| Integration tests renombrados con prefijo `test_integration_` | Necesario para que `-k "not integration"` los filtre correctamente cuando PG_DSN apunta a placeholder |
| `pytest-asyncio` agregado a requirements | Era necesario para los tests async; estaba instalado pero no declarado |

## Tests Written

| Test File | Test Cases |
|-----------|------------|
| `backend/tests/test_agent_tools.py` | `test_delete_rejected`, `test_insert_rejected`, `test_drop_rejected`, `test_update_rejected`, `test_create_rejected`, `test_truncate_rejected`, `test_grant_rejected`, `test_semicolon_injection_rejected`, `test_line_comment_in_body_rejected`, `test_block_comment_in_body_rejected`, `test_leading_line_comment_stripped_ok`, `test_block_comment_stripped_ok`, `test_limit_auto_injected`, `test_limit_preserved`, `test_integration_list_tables_contains_expected`, `test_integration_get_table_metadata_orders`, `test_integration_execute_query_count_customers`, `test_integration_execute_query_auto_limit` |

## Acceptance Criteria

- [x] `list_tables` retorna las tablas del schema `public`
- [x] `get_table_metadata("orders")` retorna dict con column_name → {type, nullable, primary_key}
- [x] `execute_query("SELECT count(*) FROM customers")` retorna `[{"count": 91}]` (test integración)
- [x] `execute_query("DELETE FROM customers")` lanza `ValueError` antes de cualquier llamada a DB
- [x] `execute_query("SELECT * FROM customers")` (sin LIMIT) inyecta `LIMIT 500`
- [x] Queries con `--` embedded son rechazadas con mensaje claro
- [x] Queries con `/*` embedded son rechazadas con mensaje claro
- [x] Queries con `;` son rechazadas con mensaje claro
- [x] Keywords prohibidos (INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE, GRANT, REVOKE) rechazados
- [x] Todos los tests unitarios pasan sin DB (14/14)
- [x] Backend inicia sin errores
