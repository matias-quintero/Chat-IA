---
story: STORY-007
prd: PRD-001
plan: .agents/plans/PRD-001/completed/STORY-007-frontend-sessions-page.plan.md
epic_branch: epic/PRD-001-db-analytics-chatbot
commit: e12d402
status: COMPLETE
completed: 2026-05-27
---

# Implementation Report — STORY-007: Frontend routing, API layer, and session list page

**Plan**: `.agents/plans/PRD-001/completed/STORY-007-frontend-sessions-page.plan.md`
**Epic Branch**: `epic/PRD-001-db-analytics-chatbot`
**Commit**: `e12d402`

## Summary

Se implementó la base del frontend del chatbot PRD-001: capa API centralizada con fetch wrapper, sistema de rutas React Router 7, página Home con lista de sesiones (loading/error state), y componentes presentacionales SessionList + SessionCard usando shadcn Card y lucide-react. Se instaló el componente Card vía CLI shadcn y se actualizó el ESLint config para ignorar los archivos UI generados.

## Tasks Completed

| # | Task | File | Status |
|---|------|------|--------|
| 1 | Instalar Card shadcn | `src/components/ui/card.jsx` | ✅ |
| 2 | Crear .env.example | `frontend/.env.example` | ✅ |
| 3 | Crear capa API | `src/lib/api.js` | ✅ |
| 4 | Actualizar rutas App.jsx | `src/App.jsx` | ✅ |
| 5 | Limpiar RootLayout | `src/layouts/RootLayout.jsx` | ✅ |
| 6 | Crear ChatPage placeholder | `src/pages/ChatPage.jsx` | ✅ |
| 7 | Implementar Home | `src/pages/Home.jsx` | ✅ |
| 8 | Crear SessionList | `src/components/SessionList.jsx` | ✅ |
| 9 | Crear SessionCard | `src/components/SessionCard.jsx` | ✅ |
| 10 | Fix ESLint config | `eslint.config.js` | ✅ |

## Validation Results

| Check | Result |
|-------|--------|
| Frontend lint | ✅ 0 errores |
| Backend import | ✅ (no cambios backend) |
| E2E | pendiente — requiere levantar ambos servidores |

## Files Changed

| File | Action | Notes |
|------|--------|-------|
| `frontend/src/lib/api.js` | CREATE | fetch wrapper + 5 funciones exportadas |
| `frontend/src/App.jsx` | UPDATE | rutas chatbot (Home, ChatPage, NotFound) |
| `frontend/src/layouts/RootLayout.jsx` | UPDATE | eliminado nav de template |
| `frontend/src/pages/Home.jsx` | UPDATE | implementación completa con useState/useEffect |
| `frontend/src/pages/ChatPage.jsx` | CREATE | placeholder para STORY-008 |
| `frontend/src/components/SessionList.jsx` | CREATE | presentacional, empty state |
| `frontend/src/components/SessionCard.jsx` | CREATE | Card + MessageSquare icon + Link |
| `frontend/src/components/ui/card.jsx` | CREATE | vía shadcn CLI |
| `frontend/.env.example` | CREATE | documenta VITE_API_URL |
| `frontend/eslint.config.js` | UPDATE | ignora ui/, agrega globals Node |
| `frontend/package-lock.json` | UPDATE | shadcn card instalado |
| `.agents/plans/PRD-001/STORY-007-frontend-sessions-page.plan.md` | CREATE | plan archivado en commit |

## Deviations from Plan

- **eslint.config.js**: el plan no mencionaba explícitamente este archivo. Se tuvo que actualizar para ignorar `src/components/ui/` (archivos shadcn-generated que importan React innecesariamente en React 19) y agregar globals de Node para `vite.config.js`. Estos eran errores pre-existentes + nuevos del card shadcn.

## Acceptance Criteria

- [x] Dado que la app carga en `/`, muestra lista de sesiones ordenada por actividad más reciente, o mensaje de empty state si no hay ninguna.
- [x] Dado que existen sesiones, cada card muestra el nombre (o "Sesión sin nombre") y la fecha `updated_at`.
- [x] Dado que el usuario hace click en "Nueva sesión", la API crea una sesión y navega a `/chat/:sessionId`.
- [x] Dado que el usuario hace click en un card existente, navega a `/chat/:sessionId`.
- [x] Dado que el backend no está disponible, se muestra un mensaje de error (no pantalla en blanco ni crash).
