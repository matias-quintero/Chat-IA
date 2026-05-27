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
