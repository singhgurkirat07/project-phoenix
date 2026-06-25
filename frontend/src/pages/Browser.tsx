import { useState } from 'react'
import { Globe, Search, ArrowRight, RefreshCw, Camera, Type, MousePointer, ChevronDown, X } from 'lucide-react'
import { api } from '../api/client'
import { cn } from '../lib/utils'

interface PageState {
  url: string
  title: string
  text_preview: string
  links_count: number
}

interface ActionResult {
  action: string
  success: boolean
  result: string
  page?: PageState
  screenshot_b64?: string
}

export function BrowserPage() {
  const [url, setUrl] = useState('')
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [currentPage, setCurrentPage] = useState<PageState | null>(null)
  const [screenshot, setScreenshot] = useState<string | null>(null)
  const [log, setLog] = useState<ActionResult[]>([])
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'navigate' | 'search' | 'extract'>('navigate')

  const addLog = (result: ActionResult) => {
    setLog((prev) => [result, ...prev.slice(0, 19)])
    if (result.page) setCurrentPage(result.page)
    if (result.screenshot_b64) setScreenshot(result.screenshot_b64)
  }

  const doAction = async (endpoint: string, body: object) => {
    setLoading(true)
    setError(null)
    try {
      const result = await api.post<ActionResult>(`/browser/${endpoint}`, body)
      addLog(result)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleNavigate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!url.trim()) return
    await doAction('navigate', { url: url.trim() })
  }

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    await doAction('search', { query: query.trim() })
  }

  const handleScreenshot = () => doAction('screenshot', {})
  const handleExtract = () => doAction('extract', {})
  const handleScrollDown = () => doAction('scroll', { direction: 'down', amount: 500 })
  const handleClose = () => api.delete('/browser/session')

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 px-6 pt-6 pb-4 border-b border-phoenix-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <Globe size={20} className="text-cyan-400" />
              Browser
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">
              Navigate, search, and extract data from any website
            </p>
          </div>
          {currentPage && (
            <button onClick={handleClose} className="text-xs text-phoenix-muted hover:text-phoenix-error transition-colors flex items-center gap-1">
              <X size={13} /> Close session
            </button>
          )}
        </div>

        {/* Action tabs */}
        <div className="flex gap-1 mb-4">
          {(['navigate', 'search', 'extract'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={cn(
                'px-3 py-1.5 rounded-lg text-xs font-medium transition-all capitalize',
                activeTab === tab
                  ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                  : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent',
              )}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* URL / Search bar */}
        {activeTab === 'navigate' && (
          <form onSubmit={handleNavigate} className="flex gap-2">
            <div className="relative flex-1">
              <Globe size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-phoenix-muted" />
              <input
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com"
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl pl-9 pr-4 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-cyan-500/50 transition-colors font-mono"
              />
            </div>
            <button type="submit" disabled={loading}
              className="px-4 py-2.5 rounded-xl bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 text-sm hover:bg-cyan-500/30 disabled:opacity-50 transition-all flex items-center gap-2">
              {loading ? <RefreshCw size={14} className="animate-spin" /> : <ArrowRight size={14} />}
              Go
            </button>
          </form>
        )}

        {activeTab === 'search' && (
          <form onSubmit={handleSearch} className="flex gap-2">
            <div className="relative flex-1">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-phoenix-muted" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search the web…"
                className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl pl-9 pr-4 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-cyan-500/50 transition-colors"
              />
            </div>
            <button type="submit" disabled={loading}
              className="px-4 py-2.5 rounded-xl bg-cyan-500/20 border border-cyan-500/30 text-cyan-400 text-sm hover:bg-cyan-500/30 disabled:opacity-50 transition-all flex items-center gap-2">
              {loading ? <RefreshCw size={14} className="animate-spin" /> : <Search size={14} />}
              Search
            </button>
          </form>
        )}

        {activeTab === 'extract' && (
          <div className="flex gap-2">
            <button onClick={handleExtract} disabled={loading || !currentPage}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-sm text-phoenix-muted hover:text-phoenix-text hover:border-phoenix-border/80 disabled:opacity-50 transition-all">
              <Type size={14} /> Extract Text
            </button>
            <button onClick={handleScreenshot} disabled={loading || !currentPage}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-sm text-phoenix-muted hover:text-phoenix-text hover:border-phoenix-border/80 disabled:opacity-50 transition-all">
              <Camera size={14} /> Screenshot
            </button>
            <button onClick={handleScrollDown} disabled={loading || !currentPage}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-sm text-phoenix-muted hover:text-phoenix-text hover:border-phoenix-border/80 disabled:opacity-50 transition-all">
              <ChevronDown size={14} /> Scroll Down
            </button>
          </div>
        )}
      </div>

      {/* Main content */}
      <div className="flex-1 overflow-hidden flex gap-0">
        {/* Left: current page info + log */}
        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="mb-4 px-4 py-2.5 rounded-xl bg-phoenix-error/10 border border-phoenix-error/30 text-xs text-phoenix-error">
              {error}
            </div>
          )}

          {/* Current page */}
          {currentPage && (
            <div className="mb-5 p-4 rounded-2xl bg-phoenix-surface border border-phoenix-border">
              <div className="flex items-start justify-between gap-2 mb-2">
                <div>
                  <p className="text-sm font-semibold text-phoenix-text">{currentPage.title}</p>
                  <p className="text-xs text-cyan-400 font-mono mt-0.5 truncate max-w-sm">{currentPage.url}</p>
                </div>
                <div className="flex gap-3 text-xs text-phoenix-muted flex-shrink-0">
                  <span>{currentPage.links_count} links</span>
                </div>
              </div>
              {currentPage.text_preview && (
                <p className="text-xs text-phoenix-muted leading-relaxed line-clamp-3">
                  {currentPage.text_preview}
                </p>
              )}
            </div>
          )}

          {/* Screenshot preview */}
          {screenshot && (
            <div className="mb-5 rounded-2xl overflow-hidden border border-phoenix-border">
              <div className="px-3 py-2 bg-phoenix-surface border-b border-phoenix-border text-xs text-phoenix-muted flex items-center gap-2">
                <Camera size={12} /> Screenshot
              </div>
              <img
                src={`data:image/png;base64,${screenshot}`}
                alt="Browser screenshot"
                className="w-full"
              />
            </div>
          )}

          {/* Action log */}
          {log.length > 0 && (
            <div>
              <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-3">Action Log</h3>
              <div className="space-y-2">
                {log.map((entry, i) => (
                  <div key={i} className={cn(
                    'p-3 rounded-xl border text-xs',
                    entry.success
                      ? 'bg-phoenix-surface border-phoenix-border'
                      : 'bg-phoenix-error/5 border-phoenix-error/30',
                  )}>
                    <div className="flex items-center gap-2 mb-1.5">
                      <span className={cn('font-mono font-medium capitalize', entry.success ? 'text-cyan-400' : 'text-phoenix-error')}>
                        {entry.action}
                      </span>
                      {!entry.success && <span className="text-phoenix-error">failed</span>}
                    </div>
                    <p className="text-phoenix-muted leading-relaxed whitespace-pre-wrap line-clamp-6">
                      {entry.result}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {!currentPage && log.length === 0 && !loading && (
            <div className="flex flex-col items-center justify-center h-40 text-phoenix-muted">
              <Globe size={32} className="opacity-30 mb-3" />
              <p className="text-sm">Navigate to a URL or search the web to get started.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
