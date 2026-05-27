import pytest

from app.agent.tools import _validate_query
from app.core.config import settings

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


def test_update_rejected():
    with pytest.raises(ValueError):
        _validate_query("UPDATE customers SET name = 'x'")


def test_create_rejected():
    with pytest.raises(ValueError):
        _validate_query("CREATE TABLE t (id INT)")


def test_truncate_rejected():
    with pytest.raises(ValueError):
        _validate_query("TRUNCATE customers")


def test_grant_rejected():
    with pytest.raises(ValueError):
        _validate_query("GRANT ALL ON customers TO user1")


def test_semicolon_injection_rejected():
    with pytest.raises(ValueError, match="Semicolons"):
        _validate_query("SELECT 1; SELECT 2")


def test_line_comment_in_body_rejected():
    with pytest.raises(ValueError, match="line comments"):
        _validate_query("SELECT 1 -- injected comment")


def test_block_comment_in_body_rejected():
    with pytest.raises(ValueError, match="block comments"):
        _validate_query("SELECT 1 /* injected */")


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


# ── Integration tests (require live Northwind DB) ─────────────────────────────

_needs_pg = pytest.mark.skipif(
    not settings.pg_dsn,
    reason="PG_DSN not configured — Northwind DB required",
)


@_needs_pg
@pytest.mark.asyncio
async def test_integration_list_tables_contains_expected():
    from app.agent.tools import list_tables
    tables = await list_tables()
    assert isinstance(tables, list)
    for expected in ("customers", "orders", "products"):
        assert expected in tables


@_needs_pg
@pytest.mark.asyncio
async def test_integration_get_table_metadata_orders():
    from app.agent.tools import get_table_metadata
    meta = await get_table_metadata("orders")
    assert isinstance(meta, dict)
    assert len(meta) > 0
    for col_info in meta.values():
        assert "type" in col_info
        assert "nullable" in col_info
        assert "primary_key" in col_info


@_needs_pg
@pytest.mark.asyncio
async def test_integration_execute_query_count_customers():
    from app.agent.tools import execute_query
    result = await execute_query("SELECT count(*) FROM customers")
    assert result == [{"count": 91}]


@_needs_pg
@pytest.mark.asyncio
async def test_integration_execute_query_auto_limit():
    from app.agent.tools import execute_query
    result = await execute_query("SELECT * FROM customers")
    assert len(result) <= 500
