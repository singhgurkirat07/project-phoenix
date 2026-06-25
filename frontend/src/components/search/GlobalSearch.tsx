import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Search, MessageSquare, Brain, StickyNote,
  CheckSquare, Target, BookOpen, X, ArrowRight, Loader2,
} from 'lucide-react'
import { useDebounce, useOnClickOutside } from '../../hooks'
import { api } from '../../api/client'
import { cn } from '../../lib/utils'

interface SearchResult {
  type: string
  id: string
  title: string
  snippet: string
  score: number
  url: string
}

const TYPE_ICONS: Record<string, React.ReactNode> = {
  conversation: <MessageSquare size={13} />,
  memory:       <Brain size={13} />,
  note:         <StickyNote size={13} />,
  task:         <CheckSquare size={13} />,
  goal:         <Target size={13} />,
  knowledge:    <BookOpen size={13} />,
}

const TYPE_COLORS: Record<string, string> = {
  conversation: '#FF6B35',
  memory:       '#A78BFA',
  note:         '#60A5FA',
  task:         '#4ADE80',
  goal:         '#F59E0B',
  knowledge:    '#F87171',
}

interface GlobalSearchProps {
  onClose: () => void
}

export function GlobalSearch({ onClose }: GlobalSearchProps) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [selectedIdx, setSelectedIdx] = useState(0)
  const debouncedQuery = useDebounce(query, 300)
  const inputRef = useRef<HTMLInputElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()

  useOnClickOutside(containerRef, onClose)

  useEffect(() => {
    inputRef.current?.focus()
  }, [])

  useEffect(() => {
    if (!debouncedQuery.trim()) {
      setResults([])
      return
    }
    const run = async () => {
      setLoading(true)
      try {
        const data = await api.get<SearchResult[]>(
          `/search?q=${encodeURIComponent(debouncedQuery)}&limit=12`
        )
        setResults(data)
        setSelectedIdx(0)
      } catch { /* ignore */ }
      finally { setLoading(false) }
    }
    run()
  }, [debouncedQuery])

  const handleSelect = (result: SearchResult) => {
    navigate(result.url)
    onClose()
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setSelectedIdx((i) => Math.min(i + 1, results.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setSelectedIdx((i) => Math.max(i - 1, 0))
    } else if (e.key === 'Enter' && results[selectedIdx]) {
      handleSelect(results[selectedIdx])
    } else if (e.key === 'Escape') {
      onClose()
    }
  }

  const grouped = results.reduce<Record<string, SearchResult[]>>((acc, r) => {
    if (!acc[r.type]) acc[r.type] = []
    acc[r.type].push(r)
    return acc
  }, {})

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-24 bg-black/70 backdrop-blur-sm animate-fade-in">
      <div ref={containerRef} className="w-full max-w-xl mx-4 animate-slide-up">
        {/* Search input */}
        <div className="flex items-center gap-3 bg-phoenix-surface border border-phoenix-border rounded-2xl px-4 py-3 shadow-2xl">
          {loading
            ? <Loader2 size={18} className="text-phoenix-muted animate-spin flex-shrink-0" />
            : <Search size={18} className="text-phoenix-muted flex-shrink-0" />
          }
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Search everything — conversations, notes, tasks, goals…"
            className="flex-1 bg-transparent text-sm text-phoenix-text placeholder-phoenix-muted/60 outline-none"
          />
          <button onClick={onClose} className="text-phoenix-muted hover:text-phoenix-text transition-colors flex-shrink-0">
            <X size={16} />
          </button>
        </div>

        {/* Results */}
        {results.length > 0 && (
          <div className="mt-2 bg-phoenix-surface border border-phoenix-border rounded-2xl shadow-2xl overflow-hidden max-h-96 overflow-y-auto">
            {Object.entries(grouped).map(([type, typeResults]) => (
              <div key={type}>
                <div className="px-4 py-2 text-xs font-semibold text-phoenix-muted uppercase tracking-wider border-b border-phoenix-border/50 bg-phoenix-bg/50 capitalize">
                  {type}s
                </div>
                {typeResults.map((result) => {
                  const globalIdx = results.indexOf(result)
                  const color = TYPE_COLORS[result.type] ?? '#8888A0'
                  return (
                    <button
                      key={result.id}
                      onClick={() => handleSelect(result)}
                      className={cn(
                        'w-full text-left px-4 py-3 flex items-start gap-3 hover:bg-white/5 transition-colors border-b border-phoenix-border/30 last:border-0',
                        selectedIdx === globalIdx && 'bg-white/5',
                      )}
                    >
                      <span className="flex-shrink-0 mt-0.5" style={{ color }}>
                        {TYPE_ICONS[result.type]}
                      </span>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-phoenix-text font-medium truncate">{result.title}</p>
                        <p className="text-xs text-phoenix-muted truncate mt-0.5">{result.snippet}</p>
                      </div>
                      <ArrowRight size={13} className="text-phoenix-muted flex-shrink-0 mt-1 opacity-0 group-hover:opacity-100" />
                    </button>
                  )
                })}
              </div>
            ))}
          </div>
        )}

        {/* Empty state */}
        {query && !loading && results.length === 0 && (
          <div className="mt-2 bg-phoenix-surface border border-phoenix-border rounded-2xl px-4 py-6 text-center">
            <p className="text-sm text-phoenix-muted">No results for "<span className="text-phoenix-text">{query}</span>"</p>
          </div>
        )}

        {/* Hint */}
        {!query && (
          <div className="mt-2 px-4 py-3 text-xs text-phoenix-muted/60 text-center">
            Type to search · <kbd className="bg-phoenix-surface border border-phoenix-border rounded px-1">↑↓</kbd> navigate · <kbd className="bg-phoenix-surface border border-phoenix-border rounded px-1">Enter</kbd> open · <kbd className="bg-phoenix-surface border border-phoenix-border rounded px-1">Esc</kbd> close
          </div>
        )}
      </div>
    </div>
  )
}
