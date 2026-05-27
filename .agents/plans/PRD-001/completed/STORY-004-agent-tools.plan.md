---
story: STORY-004
prd: PRD-001
slug: agent-tools
title: Agent tools — list_tables, get_table_metadata, execute_query with security validation
type: NEW_CAPABILITY
complexity: LARGE
epic_branch: epic/PRD-001-db-analytics-chatbot
created: 2026-05-27
---

# Plan: Agent tools — list_tables, get_table_metadata, execute_query

## Summary

STORY-004 implementa los tres tools de pydantic-ai que permiten al LLM explorar y consultar la base de datos Northwind de forma segura. Las funciones se registran como objetos `Tool(fn)` explícitos (patrón pydantic-ai para tools definidos fuera del agente) para que STORY-005 los importe y adjunte al `Agent`. El engine async de PostgreSQL read-only (`pg_database.py`) ya existe desde STORY-001.

## User Story

As a developer,
I want the three pydantic-ai agent tools implemented with strict security validation,
So that the agent can safely explore and query the Northwind PostgreSQL database without risk of data modification.

## Story Reference

- Story file: `.agents/stories/PRD-001/STORY-004-agent-tools.md`
- PRD: `.agents/PRDs/PRD-001-db-analytics-chatbot/PRD.md`

## Metadata

| Field | Value |
|-------|-------|
| Type | NEW_CAPABILITY |
| Complexity | LARGE |
| Systems Affected | backend/app/agent, backend/requirements.txt, backend/tests |
| Story | STORY-004 |
| PRD | PRD-001 |
| Epic Branch | `epic/PRD-001-db-analytics-chatbot` (commit directly on this branch) |
| Depends on | STORY-001 (pg_database.py async engine ya implementado) |
| Blocks | STORY-005 (agent definition — importará NORTHWIND_TOOLS) |

---

## Files to Change

| File | Action | Purpose |
|------|--------|---------|
| `backend/requirements.txt` | UPDATE | Agregar `pydantic-ai` |
| `backend/app/agent/__init__.py` | CREATE | Paquete vacío |
| `backend/app/agent/tools.py` | CREATE | `_validate_query` + 3 tool functions + exports `NORTHWIND_TOOLS` |
| `backend/tests/test_agent_tools.py` | CREATE | Tests de seguridad (unit, sin DB) + tests de integración (skip si no hay PG_DSN) |

---

## Tasks

### Task 1: Update `backend/requirements.txt`

- **File**: `backend/requirements.txt`
- **Action**: UPDATE
- **Change**: Agregar línea `pydantic-ai` al final del archivo.

---

### Task 2: Create `backend/app/agent/__init__.py`

- **File**: `backend/app/agent/__init__.py`
- **Action**: CREATE
- **Content**: Archivo vacío (hace del directorio un paquete Python).

---

### Task 3: Create `backend/app/agent/tools.py`

- **File**: `backend/app/agent/tools.py`
- **Action**: CREATE
- **Implement**:

```python
import re

from sqlalchemy import text

from app.core.pg_database import pg_engine

_LEADING_LINE_COMMENT = re.compile(r"^\s*--[^\n]*\n?", re.MULTILINE)
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_FORBIDDEN_KW = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


def _validate_query(query: str) -> str:
    """Validate and sanitise a query string. Returns the safe query or raises ValueError."""
    query = query.strip()
    # Strip leading -- comment lines
    query = _LEADING_LINE_COMMENT.sub("", query).strip()
    # Strip /* */ block comments
    query = _BLOCK_COMMENT.sub("", query).strip()
    # Reject any remaining -- or /* (embedded injection)
    if "--" in query:
        raise ValueError("SQL line comments ('--') are not allowed in queries")
    if "/*" in query:
        raise ValueError("SQL block comments ('/*') are not allowed in queries")
    # First token must be SELECT
    tokens = query.split()
    first = tokens[0] if tokens else ""
    if first.upper() != "SELECT":
        raise ValueError(f"Only SELECT queries are allowed. Got: {first!r}")
    # Forbidden DML/DDL keywords
    m = _FORBIDDEN_KW.search(query)
    if m:
        raise ValueError(f"Forbidden keyword '{m.group().upper()}' is not allowed")
    # No semicolons (multi-statement injection)
    if ";" in query:
        raise ValueError("Semicolons (';') are not allowed in queries")
    # Auto-inject LIMIT if absent
    if "LIMIT" not in query.upper():
        query = f"{query} LIMIT 500"
    return query


async def list_tables() -> list[str]:
    """Return the names of all tables in the public schema of the Northwind PostgreSQL database, ordered alphabetically."""
    async with pg_engine.connect() as conn:
        result = await conn.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name"
            )
        )
        return [row[0] for row in result.fetchall()]


async def get_table_metadata(table_name: str) -> dict[str, dict]:
    """Return column metadata for a given Northwind table as {column_name: {type, nullable, primary_key}}."""
    async with pg_engine.connect() as conn:
        result = await conn.execute(
            text("""
                SELECT
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    CASE WHEN kcu.column_name IS NOT NULL THEN true ELSE false END AS is_primary_key
                FROM information_schema.columns c
                LEFT JOIN information_schema.table_constraints tc
                    ON tc.table_schema = 'public'
                    AND tc.table_name  = c.table_name
                    AND tc.constraint_type = 'PRIMARY KEY'
                LEFT JOIN information_schema.key_column_usage kcu
                    ON kcu.constraint_name = tc.constraint_name
                    AND kcu.column_name    = c.column_name
                WHERE c.table_schema = 'public' AND c.table_name = :table_name
                ORDER BY c.ordinal_position
            """),
            {"table_name": table_name},
        )
        return {
            row.column_name: {
                "type": row.data_type,
                "nullable": row.is_nullable == "YES",
                "primary_key": bool(row.is_primary_key),
            }
            for row in result.fetchall()
        }


async def execute_query(query: str) -> list[dict]:
    """Execute a read-only SELECT query against the Northwind PostgreSQL database. Returns up to 500 rows as a list of dicts. Only SELECT statements are permitted."""
    safe_query = _validate_query(query)
    async with pg_engine.begin() as conn:
        await conn.execute(text("SET LOCAL statement_timeout = '10000'"))
        result = await conn.execute(text(safe_query))
        return [dict(row._mapping) for row in result.fetchall()]


from pydantic_ai import Tool  # noqa: E402

list_tables_tool = Tool(list_tables)
get_table_metadata_tool = Tool(get_table_metadata)
execute_query_tool = Tool(execute_query)

NORTHWIND_TOOLS = [list_tables_tool, get_table_metadata_tool, execute_query_tool]
```

- **Notes**:
  - `_validate_query` es sincrónica y pura — testeable sin DB.
  - `pg_engine.begin()` envuelve en una transacción para que `SET LOCAL` quede scoped a esa ejecución.
  - El `Tool(fn)` import al final evita importar pydantic-ai en los tests unitarios que mockean el módulo completo.
  - STORY-005 importará `NORTHWIND_TOOLS` y lo pasará al `Agent(..., tools=NORTHWIND_TOOLS)`.

---

### Task 4: Create `backend/tests/test_agent_tools.py`

- **File**: `backend/tests/test_agent_tools.py`
- **Action**: CREATE
- **Implement**:

```python
import pytest

from app.agent.tools import _validate_query


# ── Security unit tests (no DB required) ──────────────────────────────────────

def test_delete_rejected():
    with pytest.raises(ValueError, match="SELECT"):
        _validate_query("DELETE FROM customers")


def test_insert_rejected():
    with pytest.raises(ValueError):
        _validate_query("INSERT INTO customers VALUES (1)")


def test_drop_rejected():
    with pytest.raises(ValueError):
        _validate_query("DROP TABLE customers")


def test_grant_rejected():
    with pytest.raises(ValueError):
        _validate_query("GRANT ALL ON customers TO user1")


def test_semicolon_injection_rejected():
    with pytest.raises(ValueError, match="Semicolons"):
        _validate_query("SELECT 1; DROP TABLE customers")


def test_line_comment_in_body_rejected():
    with pytest.raises(ValueError, match="line comments"):
        _validate_query("SELECT 1 -- injected comment")


def test_leading_line_comment_stripped_ok():
    result = _validate_query("-- a comment\nSELECT 1")
    assert result == "SELECT 1 LIMIT 500"


def test_block_comment_stripped_ok():
    result = _validate_query("/* comment */\nSELECT 1")
    assert result == "SELECT 1 LIMIT 500"


def test_limit_auto_injected():
    result = _validate_query("SELECT * FROM customers")
    assert result.upper().endswith("LIMIT 500")


def test_limit_preserved():
    result = _validate_query("SELECT * FROM customers LIMIT 10")
    assert result == "SELECT * FROM customers LIMIT 10"


def test_update_rejected():
    with pytest.raises(ValueError):
        _validate_query("UPDATE customers SET name = 'x'")


def test_create_rejected():
    with pytest.raises(ValueError):
        _validate_query("CREATE TABLE t (id INT)")


def test_truncate_rejected():
    with pytest.raises(ValueError):
        _validate_query("TRUNCATE customers")


# ── Integration tests (require live Northwind DB) ─────────────────────────────

import pytest_asyncio  # noqa: E402 — kept here so unit tests don't need asyncio
from app.core.config import settings  # noqa: E402

pytestmark_integration = pytest.mark.skipif(
    not settings.pg_dsn,
    reason="PG_DSN not configured — Northwind DB required",
)


@pytestmark_integration
@pytest.mark.asyncio
async def test_list_tables_contains_expected():
    from app.agent.tools import list_tables
    tables = await list_tables()
    assert isinstance(tables, list)
    for expected in ("customers", "orders", "products"):
        assert expected in tables


@pytestmark_integration
@pytest.mark.asyncio
async def test_get_table_metadata_orders():
    from app.agent.tools import get_table_metadata
    meta = await get_table_metadata("orders")
    assert isinstance(meta, dict)
    assert len(meta) > 0
    for col_info in meta.values():
        assert "type" in col_info
        assert "nullable" in col_info
        assert "primary_key" in col_info


@pytestmark_integration
@pytest.mark.asyncio
async def test_execute_query_count_customers():
    from app.agent.tools import execute_query
    result = await execute_query("SELECT count(*) FROM customers")
    assert result == [{"count": 91}]


@pytestmark_integration
@pytest.mark.asyncio
async def test_execute_query_auto_limit():
    from app.agent.tools import execute_query
    result = await execute_query("SELECT * FROM customers")
    assert len(result) <= 500
```

- **Notes**:
  - Los tests unitarios (sin DB) se importan limpiamente sin pydantic-ai ni asyncio.
  - `pytestmark_integration` se aplica individualmente (no como módulo-level pytestmark) para que los tests unitarios no hereden el skip.
  - Los tests de integración importan los tools dentro de la función — así no fallan en el import si pydantic-ai no está instalado en el entorno de CI base.

---

## End-to-End Verification

```bash
cd backend

# 1. Instalar dependencia
pip install pydantic-ai

# 2. Solo tests unitarios de seguridad (sin DB)
pytest tests/test_agent_tools.py -k "not integration" -v

# 3. Regresión completa (29 tests previos + nuevos unitarios)
pytest -v

# 4. Tests de integración (requiere .env con PG_DSN apuntando a Northwind)
pytest tests/test_agent_tools.py -v
```

---

## Acceptance Criteria

- [ ] `list_tables` retorna las tablas del schema `public` (incluye `customers`, `orders`, `products`)
- [ ] `get_table_metadata("orders")` retorna dict con column_name → {type, nullable, primary_key}
- [ ] `execute_query("SELECT count(*) FROM customers")` retorna `[{"count": 91}]`
- [ ] `execute_query("DELETE FROM customers")` lanza `ValueError` antes de cualquier llamada a DB
- [ ] `execute_query("SELECT * FROM customers")` (sin LIMIT) inyecta `LIMIT 500` y retorna ≤ 500 filas
- [ ] Queries con `--` o `/*` embedded son rechazadas con mensaje claro
- [ ] Queries con `;` son rechazadas con mensaje claro
- [ ] Keywords prohibidos (INSERT, UPDATE, DROP, etc.) son rechazados
- [ ] Todos los tests unitarios pasan sin DB
- [ ] Backend inicia sin errores
