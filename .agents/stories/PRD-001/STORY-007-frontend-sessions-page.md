---
id: STORY-007
prd: PRD-001
slug: frontend-sessions-page
title: Frontend routing, API layer, and session list page
type: feature
priority: high
complexity: medium
phase: 3 - Frontend React
status: done
labels: [frontend, routing, sessions]
epic_branch: epic/PRD-001-db-analytics-chatbot
plan: .agents/plans/PRD-001/completed/STORY-007-frontend-sessions-page.plan.md
report: .agents/reports/PRD-001/STORY-007-frontend-sessions-page.report.md
commit: e12d402
depends_on: [STORY-003]
blocks: [STORY-008]
skills: [agent-browser]
created: 2026-05-26
updated: 2026-05-27
---

# STORY-007: Frontend routing, API layer, and session list page

## Description

As a user, I want to open the app and see all my past sessions listed with a button to create a new one, so that I can organize and access my conversations.

## Acceptance Criteria

- [ ] Given the app loads at `/`, when the home page renders, then it shows a list of existing sessions ordered by most recent activity, or an empty state message if there are none.
- [ ] Given sessions exist in the backend, when the home page loads, then each session card shows the session name (or "Sesión sin nombre" if null) and its `updated_at` date.
- [ ] Given the user clicks "Nueva sesión", when the API call completes, then a new session is created and the app navigates to `/chat/:sessionId`.
- [ ] Given the user clicks on an existing session card, when the navigation happens, then the app navigates to `/chat/:sessionId`.
- [ ] Given the backend is unreachable, when the home page tries to load sessions, then an error message is shown (not a blank screen or unhandled crash).

## Technical Notes

- Create `src/lib/api.js`: base URL from `import.meta.env.VITE_API_URL` (default `http://localhost:8000`). Export `getSessions()`, `createSession(name)`, `getSession(id)`, `deleteSession(id)`, `sendMessage(sessionId, message)`.
- `src/pages/Home.jsx`: use React `useEffect` to fetch sessions on mount. Use `useState` for `sessions`, `loading`, `error`.
- `src/components/SessionList.jsx` + `src/components/SessionCard.jsx`: pure presentational components. Style with Tailwind and shadcn `Card` component.
- Routing in `src/App.jsx` (follow React Router declarative mode from `frontend/AGENTS.md`):
  ```jsx
  <Route element={<RootLayout />}>
    <Route path="/" element={<Home />} />
    <Route path="/chat/:sessionId" element={<ChatPage />} />
    <Route path="*" element={<NotFound />} />
  </Route>
  ```
- Use `<Link>` or `useNavigate` — never raw `<a href>`.
- All Tailwind classes only — no inline styles. Use `cn()` from `@/lib/utils` for conditional classes.
- Icons from `lucide-react` (e.g. `MessageSquare`, `Plus`).
- **agent-browser skill**: verify with:
  ```bash
  agent-browser open http://localhost:5173
  agent-browser snapshot -i
  agent-browser screenshot sessions-home.png
  ```

## Dependencies

- **Blocked by**: STORY-003
- **Blocks**: STORY-008

## PRD Reference

Source: [`PRD-001/PRD.md`](../../PRDs/PRD-001-db-analytics-chatbot/PRD.md) — sections 5, 6
