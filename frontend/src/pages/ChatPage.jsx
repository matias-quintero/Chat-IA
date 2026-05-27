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
  const [messages, setMessages] = useState(null)
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(true)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    getSession(sessionId)
      .then((data) => {
        setSession(data)
        setMessages(data.messages)
      })
      .catch((err) => {
        if (err.message === "HTTP 404") setNotFound(true)
        else {
          setMessages([
            {
              id: `temp-err-init-${Date.now()}`,
              role: "error",
              content: "No se pudo cargar la sesión.",
              created_at: new Date().toISOString(),
            },
          ])
        }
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
        setMessages((prev) => [
          ...prev,
          {
            id: `temp-err-${Date.now()}`,
            role: "error",
            content: "No se pudo procesar tu pregunta. Intenta de nuevo.",
            created_at: new Date().toISOString(),
          },
        ])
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

      <ChatWindow messages={messages} />

      <ChatInput value={input} onChange={setInput} onSend={handleSend} loading={loading} />
    </div>
  )
}
