import { useEffect, useState } from 'react'
import { Search, Plus, Brain, RefreshCw, X, Database, MessageSquare, Cpu } from 'lucide-react'
import { useMemoryStore } from '../store/memoryStore'
import { MemoryCard } from '../components/memory/MemoryCard'
import { AddMemoryModal } from '../components/memory/AddMemoryModal'
import { cn } from '../lib/utils'

type FilterType = 'all' | 'fact' | 'preference' | 'goal' | 'event'

const FILTERS: { id: FilterType; label: string }[] = [
  { id: 'all',        label: 'All'         },
  { id: 'fact',       label: 'Facts'       },
  { id: 'preference', label: 'Preferences' },
  { id: 'goal',       label: 'Goals'       },
  { id: 'event',      label: 'Events'      },
]

export function MemoryPage() {
  const {
    memories,
    stats,
    searchResults,
    searchQuery,
    filterType,
    isLoading,
    loadMemories,
    loadStats,
    search,
    clearSearch,
    setFilterType,
    createMemory,
    updateMemory,
    deleteMemory,
  } = useMemoryStore()

  const [query, setQuery] = useState('')
  const [showAdd, setShowAdd] = useState(false)

  useEffect(() => {
    loadMemories()
    loadStats()
  }, [])

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (query.trim()) search(query.trim())
    else clearSearch()
  }

  const handleClearSearch = () => {
    setQuery('')
    clearSearch()
  }

  const displayedMemories = searchResults ?? memories

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 px-6 pt-6 pb-4 border-b border-phoenix-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <Brain size={20} className="text-phoenix-accent" />
              Memory Browser
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">
              Everything Phoenix remembers about you
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => { loadMemories(); loadStats() }}
              className="w-8 h-8 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors"
              title="Refresh"
            >
              <RefreshCw size={15} className={isLoading ? 'animate-spin' : ''} />
            </button>
            <button
              onClick={() => setShowAdd(true)}
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 transition-colors"
            >
              <Plus size={15} />
              Add Memory
            </button>
          </div>
        </div>

        {/* Stats row */}
        {stats && (
          <div className="flex gap-3 mb-4">
            {[
              { icon: Brain,          label: 'Memories',      value: stats.memories      },
              { icon: Cpu,            label: 'Vectors',        value: stats.vectors       },
              { icon: MessageSquare,  label: 'Conversations',  value: stats.conversations },
              { icon: Database,       label: 'Messages',       value: stats.messages      },
            ].map(({ icon: Icon, label, value }) => (
              <div
                key={label}
                className="flex items-center gap-2 px-3 py-2 rounded-xl bg-phoenix-surface border border-phoenix-border text-xs"
              >
                <Icon size={13} className="text-phoenix-accent" />
                <span className="text-phoenix-muted">{label}</span>
                <span className="font-semibold text-phoenix-text">{value.toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}

        {/* Search */}
        <form onSubmit={handleSearch} className="relative mb-4">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-phoenix-muted pointer-events-none" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Semantic search memories… (uses AI embeddings)"
            className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl pl-9 pr-9 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/60 outline-none focus:border-phoenix-accent/50 transition-colors"
          />
          {query && (
            <button
              type="button"
              onClick={handleClearSearch}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-phoenix-muted hover:text-phoenix-text transition-colors"
            >
              <X size={14} />
            </button>
          )}
        </form>

        {/* Type filter tabs */}
        <div className="flex gap-1">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              onClick={() => setFilterType(f.id)}
              className={cn(
                'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
                filterType === f.id && !searchResults
                  ? 'bg-phoenix-accent/20 text-phoenix-accent border border-phoenix-accent/30'
                  : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent',
              )}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {/* Memory list */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {/* Search result header */}
        {searchResults !== null && (
          <div className="flex items-center gap-2 mb-4 px-1">
            <Search size={13} className="text-phoenix-accent" />
            <span className="text-sm text-phoenix-muted">
              {searchResults.length} results for{' '}
              <span className="text-phoenix-text font-medium">"{searchQuery}"</span>
            </span>
            <button
              onClick={handleClearSearch}
              className="text-xs text-phoenix-muted hover:text-phoenix-text transition-colors ml-1"
            >
              Clear
            </button>
          </div>
        )}

        {isLoading && displayedMemories.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-40 gap-3 text-phoenix-muted">
            <RefreshCw size={20} className="animate-spin" />
            <p className="text-sm">Loading memories…</p>
          </div>
        ) : displayedMemories.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-40 gap-3 text-phoenix-muted">
            <Brain size={32} className="opacity-30" />
            <div className="text-center">
              <p className="text-sm font-medium">No memories yet</p>
              <p className="text-xs mt-1">
                {searchResults !== null
                  ? 'No results found. Try a different search.'
                  : 'Start chatting and Phoenix will remember important things automatically.'}
              </p>
            </div>
            {searchResults === null && (
              <button
                onClick={() => setShowAdd(true)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-phoenix-accent/20 border border-phoenix-accent/30 text-phoenix-accent text-xs hover:bg-phoenix-accent/30 transition-colors"
              >
                <Plus size={13} />
                Add your first memory
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {displayedMemories.map((mem) => (
              <MemoryCard
                key={mem.id}
                memory={mem}
                onUpdate={updateMemory}
                onDelete={deleteMemory}
              />
            ))}
          </div>
        )}
      </div>

      {/* Add modal */}
      {showAdd && (
        <AddMemoryModal
          onAdd={createMemory}
          onClose={() => setShowAdd(false)}
        />
      )}
    </div>
  )
}
