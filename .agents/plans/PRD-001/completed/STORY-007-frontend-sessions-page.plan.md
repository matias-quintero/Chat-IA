# Plan: STORY-007 — Frontend routing, API layer, and session list page

## Context

STORY-007 construye la base del frontend del chatbot PRD-001. El usuario necesita una página de inicio que liste sus sesiones pasadas y permita crear nuevas. Esta story establece: la capa API que conecta con el backend, el sistema de rutas React Router, la página Home con estado de carga/error, y los componentes presentacionales de sesión. Bloquea STORY-008 (chat page).

**Backend disponible (STORY-003 + STORY-006):**
- `GET /api/v1/sessions` → `list[{id, name, created_at, updated_at, messages}]`
- `POST /api/v1/sessions` con `{name: string|null}` → `SessionRead` (201)
- `GET /api/v1/sessions/{id}` → `SessionRead`
- `DELETE /api/v1/sessions/{id}` → 204
- `POST /api/v1/chat` con `{session_id, message}` → `{session_id, response, query_executed}`

**Stack frontend:** React 19, React Router 7 (declarative mode), Tailwind v4, shadcn/ui (radix-lyra, taupe), lucide-react, `cn()` de `@/lib/utils`. Sin TypeScript.

---

## Archivos a crear / modificar

| Archivo | Acción |
|---------|--------|
| `frontend/.env.example` | Crear — documenta `VITE_API_URL` |
| `frontend/.env` | Crear — valor local por defecto |
| `frontend/src/lib/api.js` | Crear — capa API centralizada |
| `frontend/src/App.jsx` | Modificar — nueva estructura de rutas |
| `frontend/src/layouts/RootLayout.jsx` | Modificar — limpiar nav de template |
| `frontend/src/pages/Home.jsx` | Modificar — implementación completa |
| `frontend/src/pages/ChatPage.jsx` | Crear — placeholder para STORY-008 |
| `frontend/src/components/SessionList.jsx` | Crear — componente presentacional |
| `frontend/src/components/SessionCard.jsx` | Crear — componente presentacional |
| `frontend/src/components/ui/card.jsx` | Crear vía CLI shadcn |

---

## Pasos de implementación

### 1. Instalar Card de shadcn
Desde `frontend/`:
```bash
npx shadcn@latest add card
```
Genera `src/components/ui/card.jsx` con `Card`, `CardContent`, `CardHeader`, etc.

### 2. Variables de entorno
**`frontend/.env.example`:**
```
VITE_API_URL=http://localhost:8000
```
**`frontend/.env`:** idéntico (valor real para desarrollo local).

### 3. `src/lib/api.js` — capa API
```js
const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000"

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.status === 204 ? null : res.json()
}

export const getSessions = () => request("/api/v1/sessions")
export const createSession = (name = null) =>
  request("/api/v1/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  })
export const getSession = (id) => request(`/api/v1/sessions/${id}`)
export const deleteSession = (id) =>
  request(`/api/v1/sessions/${id}`, { method: "DELETE" })
export const sendMessage = (sessionId, message) =>
  request("/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
```

### 4. `src/App.jsx` — nuevas rutas
Reemplazar con la estructura del story spec. Eliminar About/Dashboard (son artefactos del template):
```jsx
import { BrowserRouter, Routes, Route } from "react-router"
import RootLayout from "@/layouts/RootLayout"
import Home from "@/pages/Home"
import ChatPage from "@/pages/ChatPage"
import NotFound from "@/pages/NotFound"

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<RootLayout />}>
          <Route path="/" element={<Home />} />
          <Route path="/chat/:sessionId" element={<ChatPage />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
```

### 5. `src/layouts/RootLayout.jsx` — limpiar nav
Eliminar los `NavLink` de About/Dashboard (esas rutas ya no existen). Dejar solo el contenedor base con `<Outlet />`. Puede tener un header mínimo con el nombre de la app o simplemente ser un wrapper limpio.

### 6. `src/pages/ChatPage.jsx` — placeholder STORY-008
```jsx
export default function ChatPage() {
  return (
    <p className="p-8 text-muted-foreground text-sm">
      Chat — próximamente (STORY-008)
    </p>
  )
}
```

### 7. `src/pages/Home.jsx` — implementación completa
```jsx
import { useState, useEffect } from "react"
import { useNavigate } from "react-router"
import { Plus } from "lucide-react"
import { Button } from "@/components/ui/button"
import SessionList from "@/components/SessionList"
import { getSessions, createSession } from "@/lib/api"

export default function Home() {
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const navigate = useNavigate()

  useEffect(() => {
    getSessions()
      .then((data) => setSessions(data))
      .catch(() => setError("No se pudo conectar con el servidor."))
      .finally(() => setLoading(false))
  }, [])

  async function handleNewSession() {
    try {
      const session = await createSession()
      navigate(`/chat/${session.id}`)
    } catch {
      setError("No se pudo crear la sesión.")
    }
  }

  return (
    <div className="max-w-2xl mx-auto py-8 px-4 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Mis sesiones</h1>
        <Button onClick={handleNewSession}>
          <Plus className="mr-2 h-4 w-4" />
          Nueva sesión
        </Button>
      </div>
      {loading && <p className="text-sm text-muted-foreground">Cargando sesiones...</p>}
      {error && <p className="text-sm text-destructive">{error}</p>}
      {!loading && !error && <SessionList sessions={sessions} />}
    </div>
  )
}
```

### 8. `src/components/SessionList.jsx`
```jsx
import SessionCard from "@/components/SessionCard"

export default function SessionList({ sessions }) {
  if (sessions.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No hay sesiones aún. Crea una nueva para empezar.
      </p>
    )
  }
  return (
    <div className="flex flex-col gap-3">
      {sessions.map((session) => (
        <SessionCard key={session.id} session={session} />
      ))}
    </div>
  )
}
```

### 9. `src/components/SessionCard.jsx`
```jsx
import { Link } from "react-router"
import { MessageSquare } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"

export default function SessionCard({ session }) {
  const name = session.name ?? "Sesión sin nombre"
  const date = new Date(session.updated_at).toLocaleDateString("es-AR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  })

  return (
    <Link to={`/chat/${session.id}`}>
      <Card className="hover:bg-accent transition-colors cursor-pointer">
        <CardContent className="flex items-center gap-3 py-4">
          <MessageSquare className="h-5 w-5 text-muted-foreground shrink-0" />
          <div className="flex-1 min-w-0">
            <p className="font-medium truncate">{name}</p>
            <p className="text-sm text-muted-foreground">{date}</p>
          </div>
        </CardContent>
      </Card>
    </Link>
  )
}
```

---

## Verificación

1. Levantar backend: `uvicorn app.main:app --reload` desde `backend/`
2. Levantar frontend: `npm run dev` desde `frontend/`
3. Abrir `http://localhost:5173`:
   - Si no hay sesiones → mensaje "No hay sesiones aún."
   - Si hay sesiones → lista de cards con nombre y fecha
4. Click "Nueva sesión" → navega a `/chat/:id`
5. Click en card existente → navega a `/chat/:id`
6. Detener backend → recargar página → mensaje de error visible
7. `npm run lint` sin errores
8. Verificar con agent-browser:
   ```bash
   agent-browser open http://localhost:5173
   agent-browser snapshot -i
   agent-browser screenshot sessions-home.png
   ```
