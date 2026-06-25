import { Trash2, FileText, CheckCircle2, XCircle, Loader2, Clock } from 'lucide-react'
import { cn, formatBytes, formatRelativeTime } from '../../lib/utils'
import type { KnowledgeDoc } from '../../api/knowledge'

const FILE_TYPE_COLORS: Record<string, string> = {
  pdf:  '#F87171',
  md:   '#60A5FA',
  txt:  '#A78BFA',
  docx: '#4ADE80',
  html: '#F59E0B',
  csv:  '#FB923C',
  rst:  '#818CF8',
}

interface KnowledgeDocCardProps {
  doc: KnowledgeDoc
  onDelete: (id: string) => void
}

export function KnowledgeDocCard({ doc, onDelete }: KnowledgeDocCardProps) {
  const color = FILE_TYPE_COLORS[doc.file_type] ?? '#8888A0'

  const StatusIcon = () => {
    switch (doc.status) {
      case 'ready':      return <CheckCircle2 size={14} className="text-phoenix-success" />
      case 'error':      return <XCircle size={14} className="text-phoenix-error" />
      case 'processing': return <Loader2 size={14} className="text-phoenix-accent animate-spin" />
      default:           return <Clock size={14} className="text-phoenix-muted" />
    }
  }

  return (
    <div className="group flex items-center gap-3 p-3 rounded-xl bg-phoenix-surface border border-phoenix-border hover:border-phoenix-border/80 transition-all animate-fade-in">
      {/* File type badge */}
      <div
        className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0 border text-xs font-bold uppercase"
        style={{ backgroundColor: color + '15', borderColor: color + '30', color }}
      >
        {doc.file_type}
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-0.5">
          <span className="text-sm text-phoenix-text font-medium truncate">{doc.name}</span>
          <StatusIcon />
        </div>
        <div className="flex items-center gap-3 text-xs text-phoenix-muted">
          {doc.file_size && <span>{formatBytes(doc.file_size)}</span>}
          {doc.chunk_count != null && doc.status === 'ready' && (
            <span>{doc.chunk_count.toLocaleString()} chunks</span>
          )}
          {doc.status === 'error' && <span className="text-phoenix-error">Ingestion failed</span>}
          {doc.status === 'processing' && <span className="text-phoenix-accent">Processing…</span>}
          <span className="ml-auto">{formatRelativeTime(doc.created_at)}</span>
        </div>
        {/* Tags */}
        {doc.tags?.length > 0 && (
          <div className="flex gap-1 mt-1 flex-wrap">
            {doc.tags.map((tag) => (
              <span key={tag} className="text-xs px-1.5 py-0.5 rounded-full bg-phoenix-bg border border-phoenix-border text-phoenix-muted">
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Delete */}
      <button
        onClick={() => onDelete(doc.id)}
        className="opacity-0 group-hover:opacity-100 w-7 h-7 rounded-lg flex items-center justify-center text-phoenix-muted hover:text-phoenix-error hover:bg-phoenix-error/10 transition-all flex-shrink-0"
        title="Delete document"
      >
        <Trash2 size={13} />
      </button>
    </div>
  )
}
