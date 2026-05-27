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
