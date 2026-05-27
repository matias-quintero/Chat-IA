---
id: STORY-004
prd: PRD-001
slug: agent-tools
title: Agent tools — list_tables, get_table_metadata, execute_query with security validation
type: feature
priority: high
complexity: large
phase: 2 - Agent pydantic-ai
status: done
labels: [backend, agent, security, postgresql]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-004-agent-tools.plan.md
report: .agents/reports/PRD-001/STORY-004-agent-tools.report.md
commit: 4e2c36c
depends_on: [STORY-001]
blocks: [STORY-005]
skills: []
created: 2026-05-26
updated: 2026-05-27
---

# STORY-004: Agent tools — list_tables, get_table_metadata, execute_query with security validation

## Description

As a developer, I want the three pydantic-ai agent tools implemented with strict security validation, so that the agent can safely explore and query the Northwind PostgreSQL database without risk of data modification.

## Acceptance Criteria

- [ ] Given the tool `list_tables` is called, when connected to Northwind, then it returns the list of table names in the `public` schema (should include `customers`, `orders`, `products`, etc.).
- [ ] Given `get_table_metadata("orders")` is called, when connected to Northwind, then it returns a dict with each column name, data type, and whether it is nullable.
- [ ] Given `execute_query("SELECT count(*) FROM customers")`, when called, then it returns `[{"count": 91}]` (the correct Northwind count).
- [ ] Given `execute_query("DELETE FROM customers")`, when called, then it raises a `ValueError` with message indicating only SELECT is allowed — before any DB call is made.
- [ ] Given `execute_query("SELECT * FROM customers")` (no LIMIT), when called, then the injected query includes `LIMIT 500` and at most 500 rows are returned.
- [ ] Given `execute_query` is called with a valid SELECT that takes more than 10 seconds, when the timeout fires, then an error is returned and the connection is not left hanging.
- [ ] Given a query with `--` or `/*` or `;` in it, when `execute_query` is called, then it is rejected before execution with a clear error message.

## Technical Notes

- Create `app/agent/tools.py`. Tool functions are plain async Python functions decorated with `@agent.tool` (or registered explicitly — see pydantic-ai docs).
- **list_tables**: `SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name`.
- **get_table_metadata**: query `information_schema.columns` for column names and data types, plus `information_schema.table_constraints` + `key_column_usage` for PKs/FKs.
- **execute_query security layer** (in order):
  1. Strip whitespace + strip leading SQL comments (`--` lines, `/* ... */` blocks).
  2. Extract first token (split on whitespace) → must be `SELECT` (case-insensitive). Raise `ValueError` otherwise.
  3. Scan full query text for forbidden keywords: `INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`. Raise `ValueError` on match.
  4. Scan for `;` (multi-statement injection). Raise `ValueError` if found.
  5. If query does not contain `LIMIT` (case-insensitive), append `LIMIT 500`.
  6. Execute inside a transaction with `SET statement_timeout = '10000'` (10 000 ms).
- Use `pg_database.py` async engine (`asyncpg` or `psycopg` async). Connection must be `READ ONLY`.
- Return type of `execute_query`: `list[dict]` — use `row._mapping` or `dict(row)` per SQLAlchemy 2.x async result.
- All tool functions must have clear docstrings — pydantic-ai passes them to the LLM as tool descriptions.

## Dependencies

- **Blocked by**: STORY-001
- **Blocks**: STORY-005

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 7, 9
