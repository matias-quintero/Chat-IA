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
