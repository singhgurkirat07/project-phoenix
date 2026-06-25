import { useRef, useState, KeyboardEvent } from 'react'
import { Send, Paperclip } from 'lucide-react'
import { useChatStore } from '../../store/chatStore'
import { VoiceButton } from '../voice/VoiceButton'
import { cn } from '../../lib/utils'

export function InputBar() {
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const { sendMessage, isStreaming, isConnected } = useChatStore()

  const canSend = value.trim().length > 0 && !isStreaming && isConnected

  const handleSend = () => {
    if (!canSend) return
    sendMessage(value.trim())
    setValue('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleInput = () => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }

  // Voice transcript fills the input box
  const handleTranscript = (text: string) => {
    setValue((prev) => (prev ? prev + ' ' + text : text))
    textareaRef.current?.focus()
  }

  return (
    <div className="border-t border-phoenix-border bg-phoenix-bg px-4 py-3">
      <div className="flex items-end gap-2 bg-phoenix-surface border border-phoenix-border rounded-2xl px-3 py-2 focus-within:border-phoenix-accent/50 transition-colors">
        {/* Attachment (Phase 4 RAG upload) */}
        <button
          className="flex-shrink-0 mb-1 text-phoenix-muted hover:text-phoenix-text transition-colors opacity-50 cursor-not-allowed"
          title="Upload file (use Knowledge page)"
          disabled
        >
          <Paperclip size={18} />
        </button>

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onInput={handleInput}
          onKeyDown={handleKeyDown}
          placeholder={
            isStreaming
              ? 'Phoenix is thinking…'
              : isConnected
              ? 'Message Phoenix…  (Shift+Enter for new line)'
              : 'Connecting to Phoenix…'
          }
          disabled={isStreaming || !isConnected}
          rows={1}
          className={cn(
            'flex-1 bg-transparent text-sm text-phoenix-text placeholder-phoenix-muted resize-none outline-none leading-relaxed py-1 max-h-[200px] overflow-y-auto',
            (isStreaming || !isConnected) && 'opacity-50',
          )}
        />

        {/* Voice input button */}
        <VoiceButton
          onTranscript={handleTranscript}
          disabled={isStreaming || !isConnected}
          className="mb-1"
        />

        {/* Send button */}
        <button
          onClick={handleSend}
          disabled={!canSend}
          className={cn(
            'flex-shrink-0 mb-1 w-8 h-8 rounded-xl flex items-center justify-center transition-all duration-150',
            canSend
              ? 'bg-phoenix-accent text-white hover:bg-phoenix-accent/90 shadow-lg shadow-phoenix-accent/20'
              : 'bg-phoenix-border text-phoenix-muted cursor-not-allowed',
          )}
          title="Send (Enter)"
        >
          <Send size={15} />
        </button>
      </div>

      <p className="text-center text-xs text-phoenix-muted/50 mt-2">
        Phoenix runs locally — your data never leaves your machine.
      </p>
    </div>
  )
}
