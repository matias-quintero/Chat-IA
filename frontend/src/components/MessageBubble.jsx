import { AlertCircle } from "lucide-react"

export default function MessageBubble({ message }) {
  if (message.role === "error") {
    return (
      <div className="flex items-start gap-2 px-3 py-2 text-xs border border-destructive/40 bg-destructive/10 text-destructive">
        <AlertCircle className="h-3 w-3 mt-0.5 shrink-0" />
        <span>{message.content}</span>
      </div>
    )
  }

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
