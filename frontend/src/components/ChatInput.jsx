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
