import { User, Copy, Check } from 'lucide-react'
import { useState } from 'react'
import { MarkdownRenderer } from '../shared/MarkdownRenderer'
import { TTSButton } from '../voice/TTSButton'
import { AGENT_COLORS, AGENT_ICONS, formatRelativeTime } from '../../lib/utils'
import type { Message } from '../../types'

interface MessageBubbleProps {
  message: Message
  isStreaming?: boolean
}

export function MessageBubble({ message, isStreaming }: MessageBubbleProps) {
  const isUser = message.role === 'user'
  const [copied, setCopied] = useState(false)
  const agentColor = message.agent_id ? AGENT_COLORS[message.agent_id] : '#FF6B35'
  const agentIcon = message.agent_id ? AGENT_ICONS[message.agent_id] : '🔥'

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (isUser) {
    return (
      <div className="flex justify-end px-4 py-2 animate-fade-in">
        <div className="flex items-end gap-2.5 max-w-[75%]">
          <div className="flex flex-col items-end gap-1">
            <div className="bg-phoenix-accent/15 border border-phoenix-accent/25 rounded-2xl rounded-br-md px-4 py-2.5 text-sm text-phoenix-text leading-relaxed">
              {message.content}
            </div>
            <span className="text-xs text-phoenix-muted px-1">
              {formatRelativeTime(message.created_at)}
            </span>
          </div>
          <div className="w-7 h-7 rounded-full bg-phoenix-accent/20 flex items-center justify-center flex-shrink-0 mb-4">
            <User size={14} className="text-phoenix-accent" />
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex px-4 py-2 animate-fade-in group">
      <div className="flex items-start gap-2.5 max-w-[85%]">
        {/* Agent avatar */}
        <div
          className="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 text-sm border"
          style={{ backgroundColor: agentColor + '20', borderColor: agentColor + '40' }}
        >
          {agentIcon}
        </div>

        <div className="flex flex-col gap-1 min-w-0">
          {/* Agent label */}
          {message.agent_id && (
            <span className="text-xs font-medium capitalize px-0.5" style={{ color: agentColor }}>
              {message.agent_id}
            </span>
          )}

          {/* Content */}
          <div className="bg-phoenix-surface border border-phoenix-border rounded-2xl rounded-tl-md px-4 py-3">
            {isStreaming ? (
              <MarkdownRenderer content={message.content} isStreaming={true} />
            ) : (
              <MarkdownRenderer content={message.content} />
            )}
          </div>

          {/* Footer: timestamp + actions */}
          <div className="flex items-center gap-3 px-1">
            <span className="text-xs text-phoenix-muted">
              {formatRelativeTime(message.created_at)}
            </span>
            {message.tokens_used && (
              <span className="text-xs text-phoenix-muted opacity-60">
                {message.tokens_used} tokens
              </span>
            )}
            {/* Action buttons — visible on hover */}
            {!isStreaming && (
              <div className="flex items-center gap-1.5 opacity-0 group-hover:opacity-100 transition-opacity ml-auto">
                {/* TTS read-aloud */}
                <TTSButton text={message.content} />
                {/* Copy */}
                <button
                  onClick={handleCopy}
                  className="text-phoenix-muted hover:text-phoenix-text transition-colors"
                  title="Copy message"
                >
                  {copied
                    ? <Check size={13} className="text-phoenix-success" />
                    : <Copy size={13} />
                  }
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

// ── Streaming placeholder ─────────────────────────────────────────────

interface StreamingBubbleProps {
  content: string
  agentId: string
}

export function StreamingBubble({ content, agentId }: StreamingBubbleProps) {
  const agentColor = AGENT_COLORS[agentId] || '#FF6B35'
  const agentIcon = AGENT_ICONS[agentId] || '🔥'

  return (
    <div className="flex px-4 py-2">
      <div className="flex items-start gap-2.5 max-w-[85%]">
        <div
          className="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5 text-sm border animate-pulse"
          style={{ backgroundColor: agentColor + '20', borderColor: agentColor + '40' }}
        >
          {agentIcon}
        </div>

        <div className="flex flex-col gap-1 min-w-0">
          <span className="text-xs font-medium capitalize px-0.5" style={{ color: agentColor }}>
            {agentId}
          </span>
          <div className="bg-phoenix-surface border border-phoenix-border rounded-2xl rounded-tl-md px-4 py-3">
            {content ? (
              <MarkdownRenderer content={content} isStreaming={true} />
            ) : (
              <div className="flex items-center gap-1 h-5">
                <span className="w-1.5 h-1.5 bg-phoenix-muted rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-1.5 h-1.5 bg-phoenix-muted rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-1.5 h-1.5 bg-phoenix-muted rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
