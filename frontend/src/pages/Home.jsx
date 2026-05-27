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
