---
id: STORY-008
prd: PRD-001
slug: chat-page
title: Chat page with message history, send message, and message bubbles
type: feature
priority: high
complexity: medium
phase: 3 - Frontend React
status: done
labels: [frontend, chat, ui]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-008-chat-page.plan.md
report: .agents/reports/PRD-001/STORY-008-chat-page.report.md
commit: 987c52a
depends_on: [STORY-006, STORY-007]
blocks: [STORY-009]
skills: [agent-browser]
created: 2026-05-26
updated: 2026-05-27
---

# STORY-008: Chat page with message history, send message, and message bubbles

## Description

As a user, I want to open a session, see the full conversation history, type a question, and receive the agent's answer, so that I can have a complete and persistent chat experience with the database.

## Acceptance Criteria

- [ ] Given a session with prior messages, when the chat page loads at `/chat/:sessionId`, then all previous messages are displayed in chronological order (oldest at top).
- [ ] Given the user types a message and submits, when the API call is in flight, then the send button is disabled and a loading indicator is shown.
- [ ] Given the API responds successfully, when the assistant message arrives, then it is appended to the chat window and the input field is cleared.
- [ ] Given the session has no messages, when the chat page loads, then an empty state prompt is shown (e.g. "Haz una pregunta sobre los datos").
- [ ] Given the user is on the chat page, when they click the back button/link, then they return to the home page (`/`).
- [ ] Given a session ID that does not exist in the backend, when the chat page loads, then a 404 message is shown.

## Technical Notes

- `src/pages/chat/ChatPage.jsx`: use `useParams()` to get `sessionId`. Fetch session with history on mount via `api.getSession(id)`. Use `useState` for `messages`, `input`, `loading`, `error`.
- `src/components/ChatWindow.jsx`: renders list of `MessageBubble`. Auto-scroll to bottom on new message (use `useRef` + `scrollIntoView`).
- `src/components/MessageBubble.jsx`: `role="user"` → right-aligned bubble; `role="assistant"` → left-aligned. Render assistant content with `whitespace-pre-wrap` to preserve newlines and code blocks.
- `src/components/ChatInput.jsx`: textarea (not input) for multi-line messages. Submit on Enter (without Shift). Disable when `loading`.
- Use shadcn `ScrollArea` for the message list if available; otherwise a plain `div` with `overflow-y-auto`.
- After sending, optimistically append the user message to `messages` state before the API responds, then append the assistant response when it arrives.
- **agent-browser skill**: verify with:
  ```bash
  agent-browser open http://localhost:5173
  agent-browser click @new-session-btn
  agent-browser snapshot -i
  agent-browser fill @chat-input "¿Cuáles son los 5 clientes con más pedidos?"
  agent-browser press Enter
  agent-browser wait --text "pedidos"
  agent-browser screenshot chat-result.png
  ```

## Dependencies

- **Blocked by**: STORY-006, STORY-007
- **Blocks**: STORY-009

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 5, 6
