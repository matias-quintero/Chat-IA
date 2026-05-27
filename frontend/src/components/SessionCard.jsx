import { Link } from "react-router"
import { MessageSquare, Trash2 } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import { Button } from "@/components/ui/button"

export default function SessionCard({ session, onDelete }) {
  const name = session.name ?? "Sesión sin nombre"
  const date = new Date(session.updated_at).toLocaleDateString("es-AR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  })

  return (
    <div className="relative">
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
