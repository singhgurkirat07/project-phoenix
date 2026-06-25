import { useState } from 'react'
import { MessageSquare, Plus, Download, Sparkles, Search, X, Trash2 } from 'lucide-react'
import { useChatStore } from '../../store/chatStore'
import { cn, formatRelativeTime, AGENT_ICONS } from '../../lib/utils'
import { api } from '../../api/client'

export function ConversationList() {
  const {
    conversations, activeConversationId,
    setActiveConversation, startNewConversation, loadConversations,
  } = useChatStore()

  const [search, setSearch] = useState('')
  const [generatingTitle, setGeneratingTitle] = useState<string | null>(null)

  const filtered = conversations.filter((c) =>
    !search || (c.title ?? '').toLowerCase().includes(search.toLowerCase())
  )

  const handleExport = async (convId: string, format: 'markdown' | 'json' | 'txt') => {
    const res = await fetch(`/api/v1/chat/conversations/${convId}/export?format=${format}`)
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `phoenix-chat-${convId.slice(0, 8)}.${format === 'markdown' ? 'md' : format}`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleGenerateTitle = async (convId: string) => {
    setGeneratingTitle(convId)
    try {
      await api.post(`/chat/conversations/${convId}/title`, {})
      await loadConversations()
    } catch { /* ignore */ }
    finally { setGeneratingTitle(null) }
  }

  const handleDelete = async (convId: string) => {
    await api.delete(`/chat/conversations/${convId}`)
    if (activeConversationId === convId) startNewConversation()
    await loadConversations()
  }

  return (
    <div className="w-60 flex flex-col border-r border-phoenix-border bg-phoenix-bg flex-shrink-0">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-3 border-b border-phoenix-border">
        <span className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider">History</span>
        <button
          onClick={startNewConversation}
          className="w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/5 transition-colors"
          title="New conversation"
        >
          <Plus size={14} />
        </button>
      </div>

      {/* Search */}
      {conversations.length > 3 && (
        <div className="px-3 py-2 border-b border-phoenix-border">
          <div className="relative">
            <Search size={11} className="absolute left-2 top-1/2 -translate-y-1/2 text-phoenix-muted pointer-events-none" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search…"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-lg pl-6 pr-6 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
            />
            {search && (
              <button onClick={() => setSearch('')} className="absolute right-2 top-1/2 -translate-y-1/2 text-phoenix-muted hover:text-phoenix-text">
                <X size={11} />
              </button>
            )}
          </div>
        </div>
      )}

      {/* Conversation list */}
      <div className="flex-1 overflow-y-auto py-1">
        {filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full gap-2 text-phoenix-muted px-4 text-center">
            <MessageSquare size={24} className="opacity-30" />
            <p className="text-xs">{search ? 'No matching conversations.' : 'Start chatting!'}</p>
          </div>
        ) : (
          filtered.map((conv) => (
            <div
              key={conv.id}
              className={cn(
                'group relative border-l-2 transition-colors hover:bg-white/5',
                activeConversationId === conv.id ? 'border-phoenix-accent bg-white/5' : 'border-transparent',
              )}
            >
              <button
                onClick={() => setActiveConversation(conv.id)}
                className="w-full text-left px-3 py-2.5 pr-8"
              >
                <div className="flex items-center gap-1.5 min-w-0 mb-0.5">
                  <span className="text-xs flex-shrink-0">{AGENT_ICONS[conv.agent_id] ?? '🤖'}</span>
                  <span className="text-xs text-phoenix-text font-medium truncate">
                    {conv.title ?? 'New conversation'}
                  </span>
                </div>
                <div className="flex items-center gap-2 pl-4">
                  <span className="text-xs text-phoenix-muted">{formatRelativeTime(conv.updated_at)}</span>
                  <span className="text-xs text-phoenix-muted/50">{conv.message_count} msgs</span>
                </div>
              </button>

              {/* Hover actions */}
              <div className="absolute right-1 top-1/2 -translate-y-1/2 flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                {/* Generate title */}
                <button
                  onClick={(e) => { e.stopPropagation(); handleGenerateTitle(conv.id) }}
                  className="w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/10 transition-colors"
                  title="Generate AI title"
                >
                  {generatingTitle === conv.id
                    ? <span className="w-3 h-3 border border-current border-t-transparent rounded-full animate-spin" />
                    : <Sparkles size={11} />
                  }
                </button>

                {/* Export dropdown */}
                <div className="relative group/export">
                  <button
                    className="w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-accent hover:bg-white/10 transition-colors"
                    title="Export conversation"
                  >
                    <Download size={11} />
                  </button>
                  <div className="absolute right-0 top-full mt-1 w-28 bg-phoenix-surface border border-phoenix-border rounded-xl shadow-xl z-50 overflow-hidden hidden group-hover/export:block">
                    {(['markdown', 'txt', 'json'] as const).map((fmt) => (
                      <button
                        key={fmt}
                        onClick={(e) => { e.stopPropagation(); handleExport(conv.id, fmt) }}
                        className="w-full text-left px-3 py-2 text-xs text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors capitalize"
                      >
                        {fmt === 'markdown' ? 'Markdown' : fmt.toUpperCase()}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Delete */}
                <button
                  onClick={(e) => { e.stopPropagation(); handleDelete(conv.id) }}
                  className="w-6 h-6 rounded flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-colors"
                  title="Delete conversation"
                >
                  <Trash2 size={11} />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
