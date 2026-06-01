import re

from pydantic_ai import Tool
from sqlalchemy import text

from app.core.pg_database import pg_engine

_LEADING_LINE_COMMENT = re.compile(r"^\s*--[^\n]*\n?", re.MULTILINE)
_LEADING_BLOCK_COMMENT = re.compile(r"^(?:\s*/\*.*?\*/\s*)+", re.DOTALL)
_FORBIDDEN_KW = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


def _validate_query(query: str) -> str:
    """Validate and sanitise a query string. Returns the safe query or raises ValueError."""
    query = query.strip()
    query = _LEADING_LINE_COMMENT.sub("", query).strip()
    query = _LEADING_BLOCK_COMMENT.sub("", query).strip()
    if "--" in query:
        raise ValueError("SQL line comments ('--') are not allowed in queries")
    if "/*" in query:
        raise ValueError("SQL block comments ('/*') are not allowed in queries")
    tokens = query.split()
    first = tokens[0] if tokens else ""
    if first.upper() != "SELECT":
        raise ValueError(f"Only SELECT queries are allowed. Got: {first!r}")
    m = _FORBIDDEN_KW.search(query)
    if m:
        raise ValueError(f"Forbidden keyword '{m.group().upper()}' is not allowed")
    query = query.rstrip(";").rstrip()
    if "LIMIT" not in query.upper():
        query = f"{query} LIMIT 500"
    return query


async def list_tables() -> list[str] | str:
    """Return the names of all tables in the public schema of the Northwind PostgreSQL database, ordered alphabetically."""
    try:
        async with pg_engine.connect() as conn:
            result = await conn.execute(
                text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public' ORDER BY table_name"
                )
            )
            return [row[0] for row in result.fetchall()]
    except Exception as e:
        return f"Database error: {e}"


async def get_table_metadata(table_name: str) -> dict[str, dict] | str:
    """Return column metadata for a given Northwind table as {column_name: {type, nullable, primary_key}}."""
    try:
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
    except Exception as e:
        return f"Database error: {e}"


async def execute_query(query: str) -> list[dict] | str:
    """Execute a read-only SELECT query against the Northwind PostgreSQL database. Returns up to 500 rows as a list of dicts. Only SELECT statements are permitted."""
    try:
        safe_query = _validate_query(query)
    except ValueError as e:
        return str(e)
    try:
        async with pg_engine.begin() as conn:
            await conn.execute(text("SET LOCAL statement_timeout = '10000'"))
            result = await conn.execute(text(safe_query))
            return [dict(row._mapping) for row in result.fetchall()]
    except Exception as e:
        return f"SQL error: {e}"


list_tables_tool = Tool(list_tables)
get_table_metadata_tool = Tool(get_table_metadata)
execute_query_tool = Tool(execute_query)

NORTHWIND_TOOLS = [list_tables_tool, get_table_metadata_tool, execute_query_tool]
