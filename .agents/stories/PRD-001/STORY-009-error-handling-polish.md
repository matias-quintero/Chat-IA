---
id: STORY-009
prd: PRD-001
slug: error-handling-polish
title: Error handling, loading states, and delete session in UI
type: enhancement
priority: medium
complexity: small
phase: 4 - Error handling + polish
status: done
labels: [frontend, ux, error-handling]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-009-error-handling-polish.plan.md
report: .agents/reports/PRD-001/STORY-009-error-handling-polish.report.md
commit: 8a723c4
depends_on: [STORY-008]
blocks: []
skills: [agent-browser]
created: 2026-05-26
updated: 2026-05-27
---

# STORY-009: Error handling, loading states, and delete session in UI

## Description

As a user, I want to see clear error messages when something goes wrong and be able to delete sessions I no longer need, so that the app feels polished and I'm never left wondering what happened.

## Acceptance Criteria

- [ ] Given the agent rejects a query (e.g. user typed SQL with DELETE), when the response arrives, then a styled error message is shown inside the chat window — not an alert or console log.
- [ ] Given a network timeout or 500 error from the backend, when it occurs during a chat message send, then the UI shows "No se pudo procesar tu pregunta. Intenta de nuevo." and the input is re-enabled.
- [ ] Given a session card in the home page, when the user clicks the delete button (trash icon), then a confirmation prompt appears, and on confirm the session is deleted and removed from the list.
- [ ] Given the sessions list is loading, when the page first mounts, then a skeleton or spinner is shown in place of the session cards.
- [ ] Given all acceptance criteria above pass, when `npm run lint && npm run build` is run, then it completes with 0 errors.

## Technical Notes

- Error display in chat: add an error message bubble (distinct style — e.g. red border, warning icon) when `sendMessage()` rejects.
- Skeleton loading: use shadcn `Skeleton` component for the session list while `loading === true`.
- Delete confirmation: use a simple `window.confirm()` for MVP (no modal component needed). If confirmed, call `api.deleteSession(id)` and filter the session from local state.
- Re-enable input after error: the `loading` state must be set to `false` in the `catch` block of the send handler.
- No new routes or pages needed — all changes are in `Home.jsx`, `ChatPage.jsx`, and existing components.
- **agent-browser skill**: verify error case with:
  ```bash
  agent-browser open http://localhost:5173
  agent-browser click @new-session-btn
  agent-browser fill @chat-input "DELETE FROM customers"
  agent-browser press Enter
  agent-browser wait --text "No se pudo"
  agent-browser screenshot error-state.png
  ```

## Dependencies

- **Blocked by**: STORY-008
- **Blocks**: None

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 5, 11, 12
