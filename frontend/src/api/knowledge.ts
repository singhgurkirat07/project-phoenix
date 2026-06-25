const BASE = '/api/v1'

export interface KnowledgeDoc {
  id: string
  name: string
  file_type: string
  file_size: number | null
  chunk_count: number | null
  status: 'pending' | 'processing' | 'ready' | 'error'
  tags: string[]
  created_at: string
}

export interface IngestProgress {
  stage: 'extract' | 'chunk' | 'embed' | 'store' | 'done' | 'error'
  progress: number   // 0-100
  message: string
  doc_id: string
}

export interface QueryResult {
  question: string
  context: string
  sources: Array<{
    doc_id: string
    doc_name: string
    page_num: number | null
    score: number
    chunk_index: number
  }>
  chunks_found: number
}

export const knowledgeApi = {
  upload: async (file: File, tags: string[] = []): Promise<{ doc_id: string; name: string; status: string }> => {
    const form = new FormData()
    form.append('file', file)
    form.append('tags', tags.join(','))
    const res = await fetch(`${BASE}/knowledge/upload`, { method: 'POST', body: form })
    if (!res.ok) {
      const err = await res.json().catch(() => ({}))
      throw new Error(err.detail || `Upload failed: ${res.status}`)
    }
    return res.json()
  },

  list: async (): Promise<KnowledgeDoc[]> => {
    const res = await fetch(`${BASE}/knowledge`)
    if (!res.ok) throw new Error('Failed to fetch documents')
    return res.json()
  },

  get: async (id: string): Promise<KnowledgeDoc> => {
    const res = await fetch(`${BASE}/knowledge/${id}`)
    if (!res.ok) throw new Error('Document not found')
    return res.json()
  },

  delete: async (id: string): Promise<void> => {
    const res = await fetch(`${BASE}/knowledge/${id}`, { method: 'DELETE' })
    if (!res.ok) throw new Error('Delete failed')
  },

  query: async (question: string, k = 5, docIds?: string[]): Promise<QueryResult> => {
    const res = await fetch(`${BASE}/knowledge/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, k, doc_ids: docIds }),
    })
    if (!res.ok) throw new Error('Query failed')
    return res.json()
  },

  supportedTypes: async (): Promise<string[]> => {
    const res = await fetch(`${BASE}/knowledge/supported-types`)
    if (!res.ok) return []
    const data = await res.json()
    return data.extensions || []
  },

  /**
   * Subscribe to Server-Sent Events for ingestion progress.
   * Calls onProgress with each update; calls onDone/onError when finished.
   */
  streamProgress: (
    docId: string,
    onProgress: (event: IngestProgress) => void,
    onDone: () => void,
    onError: (msg: string) => void,
  ): (() => void) => {
    const es = new EventSource(`${BASE}/knowledge/${docId}/status`)
    es.onmessage = (e) => {
      try {
        const data: IngestProgress = JSON.parse(e.data)
        onProgress(data)
        if (data.stage === 'done') { es.close(); onDone() }
        if (data.stage === 'error') { es.close(); onError(data.message) }
      } catch { /* ignore parse errors */ }
    }
    es.onerror = () => { es.close(); onError('Connection lost during ingestion') }
    return () => es.close()  // cleanup fn
  },
}
