# Plan: STORY-008 — Chat page with message history, send message, and message bubbles

## Context

STORY-007 dejó `ChatPage.jsx` como un placeholder de 7 líneas. STORY-008 implementa la página de chat completa: carga el historial de mensajes al montar, permite enviar con actualización optimista, y muestra burbujas diferenciadas por rol. La API layer (`lib/api.js`) ya tiene `getSession(id)` y `sendMessage(sessionId, message)`. No hay que tocar el backend ni el router.

---

## Archivos a crear / modificar

| Archivo | Acción |
|---------|--------|
| `frontend/src/pages/ChatPage.jsx` | Reemplazar placeholder completo |
| `frontend/src/components/MessageBubble.jsx` | Crear — hoja sin dependencias nuevas |
| `frontend/src/components/ChatWindow.jsx` | Crear — usa MessageBubble |
| `frontend/src/components/ChatInput.jsx` | Crear — usa Button existente + lucide |
| `frontend/src/App.jsx` | Sin cambios |
| `frontend/src/lib/api.js` | Sin cambios |

---

## Pasos de implementación

### 1. `src/components/MessageBubble.jsx`

Props: `{ message }` — objeto `{ id, role, content, created_at }`

```jsx
export default function MessageBubble({ message }) {
  const isUser = message.role === "user"
  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[75%] px-3 py-2 text-xs rounded-none ${
          isUser
            ? "bg-primary text-primary-foreground"
            : "bg-muted text-foreground whitespace-pre-wrap"
        }`}
      >
        {message.content}
      </div>
    </div>
  )
}
```

- `whitespace-pre-wrap` solo en assistant para preservar newlines/bloques SQL.
- `rounded-none` consistente con Button y Card existentes.

### 2. `src/components/ChatWindow.jsx`

Props: `{ messages }` — array de mensajes

```jsx
import { useRef, useEffect } from "react"
import MessageBubble from "@/components/MessageBubble"

export default function ChatWindow({ messages }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  return (
    <div className="flex flex-col flex-1 overflow-y-auto px-4 py-4 gap-3">
      {messages.length === 0 ? (
        <p className="text-sm text-muted-foreground text-center mt-8">
          Haz una pregunta sobre los datos
        </p>
      ) : (
        messages.map((msg) => <MessageBubble key={msg.id} message={msg} />)
      )}
      <div ref={bottomRef} />
    </div>
  )
}
```

### 3. `src/components/ChatInput.jsx`

Props: `{ value, onChange, onSend, loading }`

```jsx
import { Send, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"

export default function ChatInput({ value, onChange, onSend, loading }) {
  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey && !loading) {
      e.preventDefault()
      if (value.trim()) onSend()
    }
  }

  return (
    <div className="flex items-end gap-2 border-t border-border px-4 py-3 shrink-0">
      <textarea
        className="flex-1 resize-none bg-transparent text-xs placeholder:text-muted-foreground focus:outline-none border border-border px-3 py-2 min-h-[36px] max-h-[120px] disabled:opacity-50"
        placeholder="Escribe tu pregunta..."
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        disabled={loading}
        rows={1}
      />
      <Button
        size="icon"
        onClick={onSend}
        disabled={loading || !value.trim()}
        aria-label="Enviar mensaje"
      >
        {loading ? <Loader2 className="animate-spin" /> : <Send />}
      </Button>
    </div>
  )
}
```

### 4. `src/pages/ChatPage.jsx` — reemplazar placeholder

```jsx
import { useState, useEffect } from "react"
import { useParams, Link } from "react-router"
import { ArrowLeft } from "lucide-react"
import { Button } from "@/components/ui/button"
import ChatWindow from "@/components/ChatWindow"
import ChatInput from "@/components/ChatInput"
import { getSession, sendMessage } from "@/lib/api"

export default function ChatPage() {
  const { sessionId } = useParams()
  const [session, setSession] = useState(null)
  const [messages, setMessages] = useState(null)  // null = cargando
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    setLoading(true)
    getSession(sessionId)
      .then((data) => {
        setSession(data)
        setMessages(data.messages)
      })
      .catch((err) => {
        if (err.message === "HTTP 404") setNotFound(true)
        else setError("No se pudo cargar la sesión.")
        setMessages([])
      })
      .finally(() => setLoading(false))
  }, [sessionId])

  async function handleSend() {
    const text = input.trim()
    if (!text || loading) return

    const userMsg = {
      id: `temp-${Date.now()}`,
      role: "user",
      content: text,
      created_at: new Date().toISOString(),
    }

    setMessages((prev) => [...prev, userMsg])
    setInput("")
    setLoading(true)
    setError(null)

    try {
      const data = await sendMessage(Number(sessionId), text)
      const assistantMsg = {
        id: `temp-a-${Date.now()}`,
        role: "assistant",
        content: data.response,
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      if (err.message === "HTTP 404") setNotFound(true)
      else {
        setError("Error al enviar el mensaje. Intenta de nuevo.")
        setMessages((prev) => prev.filter((m) => m.id !== userMsg.id))
      }
    } finally {
      setLoading(false)
    }
  }

  if (messages === null) {
    return (
      <div className="flex items-center justify-center h-screen">
        <p className="text-sm text-muted-foreground">Cargando sesión...</p>
      </div>
    )
  }

  if (notFound) {
    return (
      <div className="flex flex-col items-center justify-center h-screen gap-4">
        <p className="text-sm text-muted-foreground">Sesión no encontrada.</p>
        <Button variant="outline" asChild>
          <Link to="/">Volver al inicio</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-screen">
      <header className="flex items-center gap-3 border-b border-border px-4 py-3 shrink-0">
        <Button variant="ghost" size="icon" asChild>
          <Link to="/"><ArrowLeft /></Link>
        </Button>
        <h1 className="text-sm font-medium truncate flex-1">
          {session?.name ?? "Sesión"}
        </h1>
      </header>

      {error && (
        <div className="px-4 py-2 text-xs text-destructive bg-destructive/10 border-b border-destructive/20">
          {error}
        </div>
      )}

      <ChatWindow messages={messages} />

      <ChatInput value={input} onChange={setInput} onSend={handleSend} loading={loading} />
    </div>
  )
}
```

**Notas clave:**
- `messages === null` = sentinel de carga inicial (evita que el empty state destelle antes de cargar).
- `Number(sessionId)` porque `useParams()` devuelve strings.
- Error de `api.js`: `throw new Error(\`HTTP ${res.status}\`)` → 404 detectado con `err.message === "HTTP 404"`.
- `h-screen flex flex-col` en el wrapper raíz garantiza viewport completo independiente del RootLayout.
- Input se limpia con `setInput("")` antes del await (no en el finally).
- En error de envío: rollback del mensaje optimista por id + banner de error.

---

## Orden de implementación

1. `MessageBubble.jsx` — sin dependencias nuevas
2. `ChatWindow.jsx` — depende de MessageBubble
3. `ChatInput.jsx` — depende de Button y lucide
4. `ChatPage.jsx` — orquesta todo

---

## Verificación

1. Levantar backend (`uvicorn app.main:app --reload` desde `backend/`) y frontend (`npm run dev` desde `frontend/`)
2. Ir a `/` → crear sesión nueva → navega a `/chat/:id`
3. Verificar empty state: "Haz una pregunta sobre los datos"
4. Verificar back button: `<ArrowLeft>` vuelve a `/`
5. Enviar mensaje → burbuja user aparece optimistamente, botón disabled + spinner, respuesta assistant se agrega, input limpio
6. Navegar a `/chat/99999` → mensaje "Sesión no encontrada."
7. Recargar la página con historial existente → mensajes en orden cronológico (más viejo arriba)
