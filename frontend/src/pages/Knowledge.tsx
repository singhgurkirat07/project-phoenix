import { useEffect, useState, useRef } from 'react'
import { BookOpen, Search, RefreshCw, Database, Layers, FileText, Send } from 'lucide-react'
import { knowledgeApi, type KnowledgeDoc, type QueryResult } from '../api/knowledge'
import { UploadDropzone } from '../components/knowledge/UploadDropzone'
import { KnowledgeDocCard } from '../components/knowledge/KnowledgeDocCard'
import { MarkdownRenderer } from '../components/shared/MarkdownRenderer'
import { cn } from '../lib/utils'

type Tab = 'docs' | 'query'

export function KnowledgePage() {
  const [tab, setTab] = useState<Tab>('docs')
  const [docs, setDocs] = useState<KnowledgeDoc[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Query state
  const [question, setQuestion] = useState('')
  const [queryResult, setQueryResult] = useState<QueryResult | null>(null)
  const [querying, setQuerying] = useState(false)

  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const loadDocs = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await knowledgeApi.list()
      setDocs(data)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Poll for status updates on processing docs
  useEffect(() => {
    loadDocs()
  }, [])

  useEffect(() => {
    const hasProcessing = docs.some((d) => d.status === 'processing' || d.status === 'pending')
    if (hasProcessing && !pollRef.current) {
      pollRef.current = setInterval(loadDocs, 3000)
    } else if (!hasProcessing && pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
    return () => { if (pollRef.current) { clearInterval(pollRef.current); pollRef.current = null } }
  }, [docs])

  const handleDelete = async (id: string) => {
    try {
      await knowledgeApi.delete(id)
      setDocs((prev) => prev.filter((d) => d.id !== id))
    } catch (e: any) {
      setError(e.message)
    }
  }

  const handleQuery = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!question.trim()) return
    setQuerying(true)
    setQueryResult(null)
    try {
      const result = await knowledgeApi.query(question.trim())
      setQueryResult(result)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setQuerying(false)
    }
  }

  const readyDocs = docs.filter((d) => d.status === 'ready')
  const totalChunks = readyDocs.reduce((sum, d) => sum + (d.chunk_count ?? 0), 0)

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex-shrink-0 px-6 pt-6 pb-4 border-b border-phoenix-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-phoenix-text flex items-center gap-2">
              <BookOpen size={20} className="text-phoenix-accent" />
              Knowledge Base
            </h1>
            <p className="text-sm text-phoenix-muted mt-0.5">
              Upload documents — Phoenix will answer questions using them
            </p>
          </div>
          <button
            onClick={loadDocs}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 transition-colors"
            title="Refresh"
          >
            <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>

        {/* Stats */}
        <div className="flex gap-3 mb-4">
          {[
            { icon: FileText,  label: 'Documents', value: docs.length             },
            { icon: Database,  label: 'Indexed',   value: readyDocs.length        },
            { icon: Layers,    label: 'Chunks',    value: totalChunks.toLocaleString() },
          ].map(({ icon: Icon, label, value }) => (
            <div key={label} className="flex items-center gap-2 px-3 py-2 rounded-xl bg-phoenix-surface border border-phoenix-border text-xs">
              <Icon size={13} className="text-phoenix-accent" />
              <span className="text-phoenix-muted">{label}</span>
              <span className="font-semibold text-phoenix-text">{value}</span>
            </div>
          ))}
        </div>

        {/* Tabs */}
        <div className="flex gap-1">
          {(['docs', 'query'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={cn(
                'px-4 py-1.5 rounded-lg text-sm font-medium transition-all capitalize',
                tab === t
                  ? 'bg-phoenix-accent/20 text-phoenix-accent border border-phoenix-accent/30'
                  : 'text-phoenix-muted hover:text-phoenix-text hover:bg-white/5 border border-transparent',
              )}
            >
              {t === 'docs' ? '📄 Documents' : '🔍 Query'}
            </button>
          ))}
        </div>
      </div>

      {/* Error banner */}
      {error && (
        <div className="mx-6 mt-3 px-4 py-2.5 rounded-xl bg-phoenix-error/10 border border-phoenix-error/30 text-xs text-phoenix-error">
          {error}
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-6 py-5">
        {tab === 'docs' ? (
          <div className="max-w-2xl space-y-6">
            {/* Upload section */}
            <section>
              <h2 className="text-sm font-semibold text-phoenix-text mb-3">Upload Documents</h2>
              <UploadDropzone onUploaded={loadDocs} />
            </section>

            {/* Document list */}
            <section>
              <h2 className="text-sm font-semibold text-phoenix-text mb-3">
                Indexed Documents
                {docs.length > 0 && (
                  <span className="ml-2 text-phoenix-muted font-normal">({docs.length})</span>
                )}
              </h2>

              {docs.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-12 text-phoenix-muted">
                  <BookOpen size={32} className="opacity-30 mb-3" />
                  <p className="text-sm font-medium">No documents yet</p>
                  <p className="text-xs mt-1">Upload a PDF, Markdown, or text file above</p>
                </div>
              ) : (
                <div className="space-y-2">
                  {docs.map((doc) => (
                    <KnowledgeDocCard key={doc.id} doc={doc} onDelete={handleDelete} />
                  ))}
                </div>
              )}
            </section>
          </div>
        ) : (
          /* Query tab */
          <div className="max-w-2xl">
            <p className="text-sm text-phoenix-muted mb-4">
              Ask a question — Phoenix searches your indexed documents and returns relevant passages.
            </p>

            <form onSubmit={handleQuery} className="flex gap-2 mb-6">
              <div className="relative flex-1">
                <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-phoenix-muted pointer-events-none" />
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="e.g. What are the main concepts in chapter 3?"
                  disabled={readyDocs.length === 0}
                  className="w-full bg-phoenix-surface border border-phoenix-border rounded-xl pl-9 pr-4 py-2.5 text-sm text-phoenix-text placeholder-phoenix-muted/60 outline-none focus:border-phoenix-accent/50 transition-colors disabled:opacity-50"
                />
              </div>
              <button
                type="submit"
                disabled={!question.trim() || querying || readyDocs.length === 0}
                className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-accent text-white text-sm font-medium hover:bg-phoenix-accent/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {querying
                  ? <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  : <Send size={14} />
                }
                Search
              </button>
            </form>

            {readyDocs.length === 0 && (
              <div className="text-center py-8 text-phoenix-muted text-sm">
                Upload and index documents first to query them.
              </div>
            )}

            {queryResult && (
              <div className="space-y-4 animate-fade-in">
                {/* Sources */}
                {queryResult.sources.length > 0 && (
                  <div className="p-4 rounded-xl bg-phoenix-surface border border-phoenix-border">
                    <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-3">
                      Sources ({queryResult.chunks_found} chunks)
                    </h3>
                    <div className="space-y-1.5">
                      {queryResult.sources.map((src, i) => (
                        <div key={i} className="flex items-center justify-between text-xs">
                          <div className="flex items-center gap-2">
                            <FileText size={12} className="text-phoenix-muted" />
                            <span className="text-phoenix-text">{src.doc_name}</span>
                            {src.page_num && (
                              <span className="text-phoenix-muted">p.{src.page_num}</span>
                            )}
                          </div>
                          <div className="flex items-center gap-2">
                            <div className="w-12 h-1 rounded-full bg-phoenix-border overflow-hidden">
                              <div
                                className="h-full bg-phoenix-accent rounded-full"
                                style={{ width: `${src.score * 100}%` }}
                              />
                            </div>
                            <span className="text-phoenix-muted font-mono w-8 text-right">
                              {Math.round(src.score * 100)}%
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Retrieved context */}
                {queryResult.context ? (
                  <div className="p-4 rounded-xl bg-phoenix-surface border border-phoenix-border">
                    <h3 className="text-xs font-semibold text-phoenix-muted uppercase tracking-wider mb-3">
                      Retrieved Context
                    </h3>
                    <div className="text-xs text-phoenix-text leading-relaxed max-h-80 overflow-y-auto">
                      <MarkdownRenderer content={queryResult.context} />
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-6 text-phoenix-muted text-sm">
                    No relevant content found. Try rephrasing your question.
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
