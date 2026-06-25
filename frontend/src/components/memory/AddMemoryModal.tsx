import { useState } from 'react'
import { X, Plus, Star } from 'lucide-react'
import { cn } from '../../lib/utils'

interface AddMemoryModalProps {
  onAdd: (content: string, type: string, importance: number, tags: string[]) => Promise<void>
  onClose: () => void
}

const TYPES = ['fact', 'preference', 'goal', 'event'] as const

export function AddMemoryModal({ onAdd, onClose }: AddMemoryModalProps) {
  const [content, setContent] = useState('')
  const [type, setType] = useState<typeof TYPES[number]>('fact')
  const [importance, setImportance] = useState(0.5)
  const [tagInput, setTagInput] = useState('')
  const [tags, setTags] = useState<string[]>([])
  const [saving, setSaving] = useState(false)

  const addTag = () => {
    const t = tagInput.trim().toLowerCase()
    if (t && !tags.includes(t)) {
      setTags([...tags, t])
    }
    setTagInput('')
  }

  const removeTag = (tag: string) => setTags(tags.filter((t) => t !== tag))

  const handleSubmit = async () => {
    if (!content.trim()) return
    setSaving(true)
    try {
      await onAdd(content.trim(), type, importance, tags)
      onClose()
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-md bg-phoenix-surface border border-phoenix-border rounded-2xl shadow-2xl p-6 mx-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-base font-semibold text-phoenix-text">Add Memory</h2>
          <button onClick={onClose} className="text-phoenix-muted hover:text-phoenix-text transition-colors">
            <X size={18} />
          </button>
        </div>

        {/* Type selector */}
        <div className="mb-4">
          <label className="text-xs text-phoenix-muted block mb-2">Type</label>
          <div className="flex gap-2 flex-wrap">
            {TYPES.map((t) => (
              <button
                key={t}
                onClick={() => setType(t)}
                className={cn(
                  'px-3 py-1.5 rounded-lg text-xs capitalize border transition-all',
                  type === t
                    ? 'bg-phoenix-accent/20 border-phoenix-accent/50 text-phoenix-accent'
                    : 'bg-phoenix-bg border-phoenix-border text-phoenix-muted hover:text-phoenix-text',
                )}
              >
                {t}
              </button>
            ))}
          </div>
        </div>

        {/* Content */}
        <div className="mb-4">
          <label className="text-xs text-phoenix-muted block mb-2">Content</label>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="e.g. User prefers concise answers and dislikes filler phrases"
            className="w-full bg-phoenix-bg border border-phoenix-border rounded-xl px-3 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 resize-none transition-colors"
            rows={3}
            autoFocus
          />
        </div>

        {/* Importance */}
        <div className="mb-4">
          <label className="text-xs text-phoenix-muted block mb-2">
            Importance — {Math.round(importance * 100)}%
          </label>
          <div className="flex items-center gap-3">
            <Star size={13} className="text-phoenix-muted" />
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              value={importance}
              onChange={(e) => setImportance(parseFloat(e.target.value))}
              className="flex-1 accent-phoenix-accent"
            />
          </div>
        </div>

        {/* Tags */}
        <div className="mb-6">
          <label className="text-xs text-phoenix-muted block mb-2">Tags (optional)</label>
          <div className="flex gap-2 mb-2 flex-wrap">
            {tags.map((tag) => (
              <span
                key={tag}
                className="flex items-center gap-1 text-xs px-2 py-0.5 rounded-full bg-phoenix-bg border border-phoenix-border text-phoenix-muted"
              >
                {tag}
                <button onClick={() => removeTag(tag)} className="hover:text-phoenix-error transition-colors">
                  <X size={10} />
                </button>
              </span>
            ))}
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTag())}
              placeholder="Add tag…"
              className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-lg px-3 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
            />
            <button
              onClick={addTag}
              className="px-3 py-1.5 rounded-lg bg-phoenix-border text-phoenix-muted hover:text-phoenix-text text-xs transition-colors"
            >
              Add
            </button>
          </div>
        </div>

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={handleSubmit}
            disabled={!content.trim() || saving}
            className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            <Plus size={15} />
            {saving ? 'Saving…' : 'Save Memory'}
          </button>
          <button
            onClick={onClose}
            className="px-4 py-2.5 rounded-xl bg-phoenix-bg border border-phoenix-border text-phoenix-muted hover:text-phoenix-text text-sm transition-colors"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  )
}
