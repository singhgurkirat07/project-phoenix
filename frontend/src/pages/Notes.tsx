import { useEffect, useState, useRef } from 'react'
import { StickyNote, Plus, Trash2, Search, X, BookOpen, Code2, BookMarked, Save } from 'lucide-react'
import { useProductivityStore } from '../store/productivityStore'
import { EmptyState, ConfirmDialog } from '../components/productivity/Shared'
import { cn, formatRelativeTime } from '../lib/utils'
import type { Note } from '../api/productivity'

type NoteType = 'note' | 'journal' | 'snippet'

const TYPE_CONFIG: Record<NoteType, { icon: React.ReactNode; label: string; color: string }> = {
  note:    { icon: <StickyNote size={14} />,  label: 'Note',    color: '#A78BFA' },
  journal: { icon: <BookOpen size={14} />,    label: 'Journal', color: '#60A5FA' },
  snippet: { icon: <Code2 size={14} />,       label: 'Snippet', color: '#4ADE80' },
}

export function NotesPage() {
  const { notes, isLoading, loadNotes, createNote, updateNote, deleteNote } = useProductivityStore()

  const [activeType, setActiveType] = useState<NoteType>('note')
  const [activeNote, setActiveNote] = useState<Note | null>(null)
  const [editContent, setEditContent] = useState('')
  const [editTitle, setEditTitle] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [delConfirm, setDelConfirm] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const autoSaveRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    loadNotes(activeType)
    setActiveNote(null)
  }, [activeType])

  const filteredNotes = notes.filter((n) => {
    if (n.type !== activeType) return false
    if (searchQuery) {
      const q = searchQuery.toLowerCase()
      return (n.title?.toLowerCase().includes(q) || n.content.toLowerCase().includes(q))
    }
    return true
  })

  const handleSelectNote = (note: Note) => {
    setActiveNote(note)
    setEditContent(note.content)
    setEditTitle(note.title ?? '')
    setSaved(false)
  }

  const handleContentChange = (val: string) => {
    setEditContent(val)
    setSaved(false)
    // Auto-save after 1.5s of inactivity
    if (autoSaveRef.current) clearTimeout(autoSaveRef.current)
    autoSaveRef.current = setTimeout(() => {
      if (activeNote) handleSave(activeNote, val, editTitle)
    }, 1500)
  }

  const handleSave = async (note: Note, content: string, title: string) => {
    setSaving(true)
    try {
      await updateNote(note.id, { content, title: title || undefined })
      setSaved(true)
      await loadNotes(activeType)
    } finally {
      setSaving(false)
    }
  }

  const handleNewNote = async () => {
    const today = new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    const defaultTitles: Record<NoteType, string> = {
      note: `Note — ${today}`,
      journal: today,
      snippet: 'Untitled Snippet',
    }
    const note = await createNote(
      activeType === 'journal' ? '' : '# New Note\n\n',
      defaultTitles[activeType],
      activeType,
    )
    await loadNotes(activeType)
    handleSelectNote(note)
  }

  const handleDelete = async (id: string) => {
    await deleteNote(id)
    if (activeNote?.id === id) setActiveNote(null)
    setDelConfirm(null)
    await loadNotes(activeType)
  }

  return (
    <div className="flex flex-1 overflow-hidden">
      {/* Left panel */}
      <div className="w-64 flex-shrink-0 flex flex-col border-r border-phoenix-border bg-phoenix-bg">
        {/* Type tabs */}
        <div className="flex border-b border-phoenix-border">
          {(Object.entries(TYPE_CONFIG) as [NoteType, typeof TYPE_CONFIG[NoteType]][]).map(([type, cfg]) => (
            <button
              key={type}
              onClick={() => setActiveType(type)}
              title={cfg.label}
              className={cn(
                'flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs font-medium border-b-2 transition-all',
                activeType === type
                  ? 'border-phoenix-accent text-phoenix-accent'
                  : 'border-transparent text-phoenix-muted hover:text-phoenix-text',
              )}
            >
              {cfg.icon}
              <span className="hidden sm:block">{cfg.label}</span>
            </button>
          ))}
        </div>

        {/* Search + New */}
        <div className="px-3 py-2 border-b border-phoenix-border flex gap-1.5">
          <div className="relative flex-1">
            <Search size={12} className="absolute left-2 top-1/2 -translate-y-1/2 text-phoenix-muted pointer-events-none" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search…"
              className="w-full bg-phoenix-surface border border-phoenix-border rounded-lg pl-6 pr-2 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
            />
          </div>
          <button
            onClick={handleNewNote}
            className="w-7 h-7 rounded-lg flex items-center justify-center bg-phoenix-accent text-white hover:bg-phoenix-accent/90 transition-colors flex-shrink-0"
            title="New note"
          >
            <Plus size={13} />
          </button>
        </div>

        {/* Note list */}
        <div className="flex-1 overflow-y-auto py-1">
          {filteredNotes.length === 0 ? (
            <p className="text-xs text-phoenix-muted px-4 py-6 text-center">
              No {activeType}s yet.<br />Click + to create one.
            </p>
          ) : (
            filteredNotes.map((note) => (
              <button
                key={note.id}
                onClick={() => handleSelectNote(note)}
                className={cn(
                  'w-full text-left px-3 py-2.5 border-l-2 hover:bg-white/5 transition-all',
                  activeNote?.id === note.id ? 'border-phoenix-accent bg-white/5' : 'border-transparent',
                )}
              >
                <p className={cn(
                  'text-xs font-medium truncate mb-0.5',
                  activeNote?.id === note.id ? 'text-phoenix-text' : 'text-phoenix-muted',
                )}>
                  {note.title || '(untitled)'}
                </p>
                <p className="text-xs text-phoenix-muted/60 truncate">
                  {note.content.replace(/[#*`]/g, '').slice(0, 50)}
                </p>
                <p className="text-xs text-phoenix-muted/40 mt-0.5">
                  {formatRelativeTime(note.updated_at)}
                </p>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Editor panel */}
      <div className="flex-1 flex flex-col min-w-0">
        {!activeNote ? (
          <EmptyState
            icon={<StickyNote size={24} />}
            title={`No ${activeType} selected`}
            description={`Choose a ${activeType} from the left or create a new one.`}
            action={
              <button
                onClick={handleNewNote}
                className="flex items-center gap-2 px-4 py-2 rounded-xl bg-phoenix-accent text-white text-sm hover:bg-phoenix-accent/90 transition-colors"
              >
                <Plus size={14} /> New {activeType}
              </button>
            }
          />
        ) : (
          <>
            {/* Editor header */}
            <div className="flex items-center justify-between px-5 py-3 border-b border-phoenix-border flex-shrink-0">
              <input
                type="text"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                placeholder="Title…"
                className="flex-1 bg-transparent text-base font-semibold text-phoenix-text placeholder-phoenix-muted/40 outline-none"
              />
              <div className="flex items-center gap-2">
                {saving && <span className="text-xs text-phoenix-muted">Saving…</span>}
                {saved && !saving && <span className="text-xs text-phoenix-success">Saved</span>}
                <button
                  onClick={() => handleSave(activeNote, editContent, editTitle)}
                  disabled={saving}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-phoenix-accent/15 border border-phoenix-accent/30 text-phoenix-accent text-xs hover:bg-phoenix-accent/25 transition-colors"
                >
                  <Save size={12} /> Save
                </button>
                <button
                  onClick={() => setDelConfirm(activeNote.id)}
                  className="w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-colors"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>

            {/* Textarea */}
            <textarea
              value={editContent}
              onChange={(e) => handleContentChange(e.target.value)}
              placeholder={
                activeType === 'journal'
                  ? 'What happened today? What did you learn?'
                  : activeType === 'snippet'
                  ? '```python\n# Your code here\n```'
                  : 'Start writing…'
              }
              className="flex-1 bg-transparent px-5 py-4 text-sm text-phoenix-text placeholder-phoenix-muted/40 outline-none resize-none font-mono leading-relaxed"
              spellCheck={activeType !== 'snippet'}
            />

            {/* Footer */}
            <div className="px-5 py-2 border-t border-phoenix-border flex items-center justify-between text-xs text-phoenix-muted/60">
              <span>{editContent.length} chars · {editContent.split(/\s+/).filter(Boolean).length} words</span>
              <span>{formatRelativeTime(activeNote.updated_at)}</span>
            </div>
          </>
        )}
      </div>

      {delConfirm && (
        <ConfirmDialog
          title="Delete this note?"
          message="This action cannot be undone."
          destructive
          onConfirm={() => handleDelete(delConfirm)}
          onCancel={() => setDelConfirm(null)}
        />
      )}
    </div>
  )
}
