import { useEffect, useRef } from 'react'
import { MessageBubble, StreamingBubble } from './MessageBubble'
import { useChatStore } from '../../store/chatStore'
import { Flame } from 'lucide-react'
import { AGENT_ICONS } from '../../lib/utils'

const SUGGESTIONS = [
  'Explain how async/await works in Python',
  'Help me plan my week and set priorities',
  'Write a README for my GitHub project',
  'Research the latest trends in AI tooling',
]

export function ChatWindow() {
  const {
    activeConversationId,
    messages,
    streamingContent,
    isStreaming,
    activeAgent,
    sendMessage,
  } = useChatStore()

  const bottomRef = useRef<HTMLDivElement>(null)
  const activeMessages = activeConversationId ? (messages[activeConversationId] || []) : []
  const isEmpty = activeMessages.length === 0 && !isStreaming

  // Auto-scroll to bottom on new content
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [activeMessages.length, streamingContent])

  if (isEmpty) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center px-6 text-center select-none">
        {/* Hero */}
        <div className="w-16 h-16 rounded-2xl bg-phoenix-accent/10 border border-phoenix-accent/30 flex items-center justify-center text-3xl mb-4 animate-pulse-glow">
          🔥
        </div>
        <h1 className="text-2xl font-bold text-phoenix-text mb-1">Phoenix AI</h1>
        <p className="text-phoenix-muted text-sm mb-8 max-w-sm">
          Your local-first AI operating system. Private, fast, and always learning.
        </p>

        {/* Active agent indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-phoenix-surface border border-phoenix-border text-xs text-phoenix-muted mb-8">
          <span>{AGENT_ICONS[activeAgent]}</span>
          <span className="capitalize">{activeAgent}</span>
          <span>is ready</span>
        </div>

        {/* Suggestions */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-w-lg w-full">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => sendMessage(s)}
              className="text-left px-4 py-3 rounded-xl bg-phoenix-surface border border-phoenix-border hover:border-phoenix-accent/40 hover:bg-white/5 transition-all text-xs text-phoenix-muted hover:text-phoenix-text leading-relaxed"
            >
              {s}
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto py-4">
      {/* Messages */}
      {activeMessages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}

      {/* Streaming response */}
      {isStreaming && (
        <StreamingBubble content={streamingContent} agentId={activeAgent} />
      )}

      {/* Scroll anchor */}
      <div ref={bottomRef} className="h-4" />
    </div>
  )
}
