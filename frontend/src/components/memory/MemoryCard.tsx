import { useState } from 'react'
import { Pencil, Trash2, Check, X, Star } from 'lucide-react'
import { cn, formatRelativeTime } from '../../lib/utils'
import type { Memory } from '../../api/memory'

const TYPE_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  fact:       { label: 'Fact',       color: '#60A5FA', bg: 'rgba(96,165,250,0.1)'  },
  preference: { label: 'Preference', color: '#A78BFA', bg: 'rgba(167,139,250,0.1)' },
  goal:       { label: 'Goal',       color: '#4ADE80', bg: 'rgba(74,222,128,0.1)'  },
  event:      { label: 'Event',      color: '#F59E0B', bg: 'rgba(245,158,11,0.1)'  },
}

interface MemoryCardProps {
  memory: Memory
  onUpdate: (id: string, content: string, importance: number) => Promise<void>
  onDelete: (id: string) => Promise<void>
}

export function MemoryCard({ memory, onUpdate, onDelete }: MemoryCardProps) {
  const [editing, setEditing] = useState(false)
  const [editContent, setEditContent] = useState(memory.content)
  const [editImportance, setEditImportance] = useState(memory.importance)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const cfg = TYPE_CONFIG[memory.type] ?? TYPE_CONFIG.fact

  const handleSave = async () => {
    setSaving(true)
    try {
      await onUpdate(memory.id, editContent, editImportance)
      setEditing(false)
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    setDeleting(true)
    try {
      await onDelete(memory.id)
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className={cn(
      'group relative p-4 rounded-xl border border-phoenix-border bg-phoenix-surface',
      'hover:border-phoenix-border/80 transition-all duration-150 animate-fade-in',
    )}>
      {/* Header row */}
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-2 flex-wrap">
          {/* Type badge */}
          <span
            className="text-xs px-2 py-0.5 rounded-full font-medium"
            style={{ color: cfg.color, backgroundColor: cfg.bg }}
          >
            {cfg.label}
          </span>

          {/* Tags */}
          {memory.tags?.map((tag) => (
            <span key={tag} className="text-xs px-2 py-0.5 rounded-full bg-phoenix-bg border border-phoenix-border text-phoenix-muted">
              {tag}
            </span>
          ))}
        </div>

        {/* Actions — visible on hover */}
        {!editing && (
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={() => setEditing(true)}
              className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors"
              title="Edit"
            >
              <Pencil size={13} />
            </button>
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-colors"
              title="Delete"
            >
              {deleting ? (
                <span className="w-3 h-3 border border-current border-t-transparent rounded-full animate-spin" />
              ) : (
                <Trash2 size={13} />
              )}
            </button>
          </div>
        )}
      </div>

      {/* Content */}
      {editing ? (
        <div className="space-y-3">
          <textarea
            value={editContent}
            onChange={(e) => setEditContent(e.target.value)}
            className="w-full bg-phoenix-bg border border-phoenix-border rounded-lg px-3 py-2 text-sm text-phoenix-text outline-none focus:border-phoenix-accent/50 resize-none"
            rows={3}
            autoFocus
          />

          {/* Importance slider */}
          <div className="flex items-center gap-3">
            <Star size={13} className="text-phoenix-muted flex-shrink-0" />
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              value={editImportance}
              onChange={(e) => setEditImportance(parseFloat(e.target.value))}
              className="flex-1 accent-phoenix-accent"
            />
            <span className="text-xs text-phoenix-muted w-8 text-right">
              {Math.round(editImportance * 100)}%
            </span>
          </div>

          {/* Save/cancel */}
          <div className="flex gap-2">
            <button
              onClick={handleSave}
              disabled={saving}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-phoenix-accent text-white text-xs font-medium hover:bg-phoenix-accent/90 transition-colors"
            >
              <Check size={12} />
              {saving ? 'Saving…' : 'Save'}
            </button>
            <button
              onClick={() => { setEditing(false); setEditContent(memory.content) }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-phoenix-border text-phoenix-muted text-xs hover:text-phoenix-text transition-colors"
            >
              <X size={12} />
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <p className="text-sm text-phoenix-text leading-relaxed">{memory.content}</p>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between mt-3 pt-2 border-t border-phoenix-border/50">
        {/* Importance bar */}
        <div className="flex items-center gap-2">
          <div className="w-16 h-1 rounded-full bg-phoenix-border overflow-hidden">
            <div
              className="h-full rounded-full transition-all"
              style={{
                width: `${memory.importance * 100}%`,
                backgroundColor: cfg.color,
              }}
            />
          </div>
          <span className="text-xs text-phoenix-muted">{Math.round(memory.importance * 100)}%</span>
        </div>

        <span className="text-xs text-phoenix-muted">
          {formatRelativeTime(memory.created_at)}
        </span>
      </div>

      {/* Semantic score if from search */}
      {memory.score !== undefined && (
        <div className="absolute top-3 right-3">
          <span className="text-xs px-1.5 py-0.5 rounded bg-phoenix-bg border border-phoenix-border text-phoenix-muted font-mono">
            {Math.round(memory.score * 100)}%
          </span>
        </div>
      )}
    </div>
  )
}
