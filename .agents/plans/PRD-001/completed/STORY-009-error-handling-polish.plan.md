# Plan: STORY-009 — Error handling, loading states, and delete session in UI

## Context

STORY-008 entregó la página de chat con historial de mensajes. Ahora se necesita pulir la UX con: mensajes de error estilizados dentro del chat (no banners ni alerts), skeleton loading en la lista de sesiones, y la capacidad de eliminar sesiones desde la Home.

---

## Archivos a modificar/crear (6)

### 1. `frontend/src/components/ui/skeleton.jsx` — CREAR

Skeleton component siguiendo el patrón shadcn (animate-pulse). No requiere CLI.

```jsx
import { cn } from "@/lib/utils"

function Skeleton({ className, ...props }) {
  return <div className={cn("animate-pulse rounded-md bg-muted", className)} {...props} />
}
export { Skeleton }
```

---

### 2. `frontend/src/components/MessageBubble.jsx` — MODIFICAR

Agregar rama de renderizado para `role === "error"` con borde rojo e ícono `AlertCircle`.

- Importar `AlertCircle` de `lucide-react`
- Antes del ternario user/assistant existente, agregar:

```jsx
if (message.role === "error") {
  return (
    <div className="flex items-start gap-2 px-3 py-2 text-xs border border-destructive/40 bg-destructive/10 text-destructive">
      <AlertCircle className="h-3 w-3 mt-0.5 shrink-0" />
      <span>{message.content}</span>
    </div>
  )
}
```

---

### 3. `frontend/src/pages/ChatPage.jsx` — MODIFICAR

**A.** En el `catch` de `handleSend`: reemplazar `setError(...)` + `setMessages(filter)` por un error bubble en el array de mensajes:
```js
setMessages(prev => [...prev, {
  id: `temp-err-${Date.now()}`,
  role: "error",
  content: "No se pudo procesar tu pregunta. Intenta de nuevo.",
  created_at: new Date().toISOString(),
}])
// NO eliminar el mensaje del usuario (userMsg se queda visible)
```

**B.** Eliminar el banner JSX sobre `<ChatWindow>`:
```jsx
// Eliminar:
{error && (
  <div className="px-4 py-2 text-xs text-destructive bg-destructive/10 border-b border-destructive/20">
    {error}
  </div>
)}
```

**C.** El estado `error` y `setError` quedan solo para errores de carga inicial (getSession), no para sendMessage.

---

### 4. `frontend/src/components/SessionCard.jsx` — MODIFICAR

- Aceptar prop `onDelete`
- Importar `Trash2` de `lucide-react` y `Button` de `@/components/ui/button`
- Cambiar estructura: un `div relative` envuelve la `<Link>` + un `<Button>` absoluto con el ícono trash

```jsx
export default function SessionCard({ session, onDelete }) {
  return (
    <div className="relative">
      <Link to={`/chat/${session.id}`}>
        <Card>...</Card>   {/* mismo contenido actual */}
      </Link>
      <Button
        variant="ghost"
        size="icon-sm"
        className="absolute top-2 right-2 text-muted-foreground hover:text-destructive"
        onClick={(e) => {
          e.preventDefault()
          e.stopPropagation()
          if (window.confirm("¿Eliminar esta sesión?")) onDelete(session.id)
        }}
      >
        <Trash2 className="h-4 w-4" />
      </Button>
    </div>
  )
}
```

---

### 5. `frontend/src/components/SessionList.jsx` — MODIFICAR

Aceptar y pasar `onDelete` a cada `SessionCard`:

```jsx
export default function SessionList({ sessions, onDelete }) {
  // ...
  sessions.map((session) => (
    <SessionCard key={session.id} session={session} onDelete={onDelete} />
  ))
}
```

---

### 6. `frontend/src/pages/Home.jsx` — MODIFICAR

**A.** Importar `Skeleton` y `deleteSession`:
```js
import { Skeleton } from "@/components/ui/skeleton"
import { getSessions, createSession, deleteSession } from "@/lib/api"
```

**B.** Reemplazar texto de loading por skeletons:
```jsx
// Antes: {loading && <p>Cargando sesiones...</p>}
// Después:
{loading && (
  <div className="flex flex-col gap-3">
    {[1, 2, 3].map((i) => <Skeleton key={i} className="h-16 w-full" />)}
  </div>
)}
```

**C.** Agregar handler de delete y pasar a SessionList:
```jsx
async function handleDeleteSession(id) {
  await deleteSession(id)
  setSessions((prev) => prev.filter((s) => s.id !== id))
}

// En JSX:
<SessionList sessions={sessions} onDelete={handleDeleteSession} />
```

---

## Cadena de props para onDelete

```
Home.handleDeleteSession(id) → calls deleteSession(id), filters setSessions
  ↓ onDelete={handleDeleteSession}
SessionList
  ↓ onDelete={onDelete}
SessionCard → Button onClick → window.confirm → onDelete(session.id)
```

---

## Verificación

1. **AC1 + AC2 (error bubble en chat)**:
   - Abrir una sesión de chat
   - Throttle a Offline en DevTools → enviar mensaje → debe aparecer bubble rojo con "No se pudo procesar tu pregunta. Intenta de nuevo." y el input re-habilitado
   - Verificar: no hay banner sobre ChatWindow, el mensaje del usuario queda visible

2. **AC3 (delete session)**:
   - En Home, hover sobre una session card → ver ícono trash
   - Click trash → confirm dialog → cancelar: sesión sigue
   - Click trash → confirm dialog → confirmar: sesión desaparece de la lista sin reload

3. **AC4 (skeleton loading)**:
   - Throttle red en DevTools → navegar a Home
   - Debe mostrar 3 skeleton cards animados, NO el texto "Cargando sesiones..."

4. **AC5 (lint + build)**:
   ```
   cd frontend && npm run lint && npm run build
   ```
   - 0 errores. Verificar especialmente imports no usados en ChatPage.jsx

---

## Orden de implementación

1. `skeleton.jsx` (sin dependencias)
2. `MessageBubble.jsx` (standalone)
3. `SessionCard.jsx` + `SessionList.jsx` (juntos, cadena de props)
4. `Home.jsx` (depende de SessionList aceptando onDelete)
5. `ChatPage.jsx` (depende de MessageBubble soportando role: "error")
