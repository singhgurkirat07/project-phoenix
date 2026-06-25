import { useCallback, useRef, useState } from 'react'
import { Upload, FileText, X, Tag } from 'lucide-react'
import { knowledgeApi, type IngestProgress } from '../../api/knowledge'
import { cn, formatBytes } from '../../lib/utils'

const ACCEPTED = '.pdf,.md,.txt,.docx,.html,.rst,.csv,.log'

interface UploadDropzoneProps {
  onUploaded: () => void
}

interface UploadItem {
  file: File
  docId: string | null
  status: 'queued' | 'uploading' | 'processing' | 'done' | 'error'
  progress: number
  message: string
  error: string | null
}

export function UploadDropzone({ onUploaded }: UploadDropzoneProps) {
  const [items, setItems] = useState<UploadItem[]>([])
  const [dragging, setDragging] = useState(false)
  const [tagInput, setTagInput] = useState('')
  const [tags, setTags] = useState<string[]>([])
  const inputRef = useRef<HTMLInputElement>(null)
  const cleanupRefs = useRef<Record<string, () => void>>({})

  const updateItem = (idx: number, patch: Partial<UploadItem>) =>
    setItems((prev) => prev.map((item, i) => (i === idx ? { ...item, ...patch } : item)))

  const processFile = async (file: File) => {
    const idx = items.length
    const newItem: UploadItem = {
      file,
      docId: null,
      status: 'uploading',
      progress: 0,
      message: 'Uploading…',
      error: null,
    }
    setItems((prev) => [...prev, newItem])

    try {
      // Upload
      const { doc_id } = await knowledgeApi.upload(file, tags)
      updateItem(idx, { docId: doc_id, status: 'processing', progress: 5, message: 'Uploaded. Processing…' })

      // Stream progress via SSE
      const cleanup = knowledgeApi.streamProgress(
        doc_id,
        (event: IngestProgress) => {
          updateItem(idx, {
            progress: event.progress,
            message: event.message,
            status: event.stage === 'done' ? 'done' : event.stage === 'error' ? 'error' : 'processing',
            error: event.stage === 'error' ? event.message : null,
          })
        },
        () => {
          updateItem(idx, { status: 'done', progress: 100 })
          onUploaded()
        },
        (msg) => {
          updateItem(idx, { status: 'error', error: msg })
        },
      )
      cleanupRefs.current[doc_id] = cleanup
    } catch (e: any) {
      updateItem(idx, { status: 'error', error: e.message, message: e.message })
    }
  }

  const handleFiles = (files: FileList | null) => {
    if (!files) return
    Array.from(files).forEach(processFile)
  }

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    handleFiles(e.dataTransfer.files)
  }, [tags])

  const removeItem = (idx: number) => {
    const item = items[idx]
    if (item.docId && cleanupRefs.current[item.docId]) {
      cleanupRefs.current[item.docId]()
    }
    setItems((prev) => prev.filter((_, i) => i !== idx))
  }

  const addTag = () => {
    const t = tagInput.trim().toLowerCase()
    if (t && !tags.includes(t)) setTags([...tags, t])
    setTagInput('')
  }

  return (
    <div className="space-y-4">
      {/* Tags */}
      <div>
        <label className="text-xs text-phoenix-muted block mb-2">Tags for uploaded files</label>
        <div className="flex items-center gap-2 flex-wrap mb-2">
          {tags.map((tag) => (
            <span key={tag} className="flex items-center gap-1 text-xs px-2 py-0.5 rounded-full bg-phoenix-bg border border-phoenix-border text-phoenix-muted">
              <Tag size={10} />{tag}
              <button onClick={() => setTags(tags.filter((t) => t !== tag))} className="hover:text-phoenix-error ml-0.5">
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
            onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addTag() } }}
            placeholder="Add tag (Enter)…"
            className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-lg px-3 py-1.5 text-xs text-phoenix-text placeholder-phoenix-muted/50 outline-none focus:border-phoenix-accent/50 transition-colors"
          />
          <button onClick={addTag} className="px-3 py-1.5 rounded-lg bg-phoenix-border text-xs text-phoenix-muted hover:text-phoenix-text transition-colors">
            Add
          </button>
        </div>
      </div>

      {/* Drop zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={cn(
          'border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all',
          dragging
            ? 'border-phoenix-accent bg-phoenix-accent/10'
            : 'border-phoenix-border hover:border-phoenix-accent/50 hover:bg-white/5',
        )}
      >
        <input
          ref={inputRef}
          type="file"
          multiple
          accept={ACCEPTED}
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        <Upload size={28} className={cn('mx-auto mb-3 transition-colors', dragging ? 'text-phoenix-accent' : 'text-phoenix-muted')} />
        <p className="text-sm font-medium text-phoenix-text mb-1">
          {dragging ? 'Drop to upload' : 'Drop files here or click to browse'}
        </p>
        <p className="text-xs text-phoenix-muted">
          PDF, Markdown, TXT, DOCX, HTML — multiple files OK
        </p>
      </div>

      {/* Upload queue */}
      {items.length > 0 && (
        <div className="space-y-2">
          {items.map((item, idx) => (
            <div key={idx} className="p-3 rounded-xl bg-phoenix-surface border border-phoenix-border">
              <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-2 min-w-0">
                  <FileText size={14} className="text-phoenix-muted flex-shrink-0" />
                  <span className="text-xs text-phoenix-text truncate font-medium">{item.file.name}</span>
                  <span className="text-xs text-phoenix-muted flex-shrink-0">{formatBytes(item.file.size)}</span>
                </div>
                <button onClick={() => removeItem(idx)} className="text-phoenix-muted hover:text-phoenix-text transition-colors flex-shrink-0">
                  <X size={13} />
                </button>
              </div>

              {/* Progress bar */}
              <div className="w-full h-1.5 bg-phoenix-border rounded-full overflow-hidden mb-1.5">
                <div
                  className={cn(
                    'h-full rounded-full transition-all duration-300',
                    item.status === 'done'  ? 'bg-phoenix-success' :
                    item.status === 'error' ? 'bg-phoenix-error'   : 'bg-phoenix-accent',
                  )}
                  style={{ width: `${item.progress}%` }}
                />
              </div>

              <p className={cn(
                'text-xs',
                item.status === 'error'  ? 'text-phoenix-error'   :
                item.status === 'done'   ? 'text-phoenix-success'  : 'text-phoenix-muted',
              )}>
                {item.error || item.message}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
