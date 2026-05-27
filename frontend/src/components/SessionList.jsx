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
