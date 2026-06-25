import { api } from './client'

export interface Memory {
  id: string
  type: 'fact' | 'preference' | 'goal' | 'event'
  content: string
  source: string | null
  importance: number
  tags: string[]
  created_at: string
  updated_at: string
  score?: number
}

export interface MemoryStats {
  memories: number
  conversations: number
  messages: number
  vectors: number
}

export const memoryApi = {
  list: (type?: string, limit = 50, offset = 0) => {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
    if (type) params.set('type', type)
    return api.get<Memory[]>(`/memory?${params}`)
  },

  search: (q: string, k = 10) =>
    api.get<{ query: string; results: Memory[]; count: number }>(
      `/memory/search?q=${encodeURIComponent(q)}&k=${k}`
    ),

  create: (body: { content: string; type: string; importance: number; tags: string[] }) =>
    api.post<{ id: string; created: boolean }>('/memory', body),

  update: (id: string, body: { content?: string; importance?: number }) =>
    api.put<{ updated: boolean }>(`/memory/${id}`, body),

  delete: (id: string) =>
    api.delete<{ deleted: string }>(`/memory/${id}`),

  stats: () => api.get<MemoryStats>('/memory/stats'),
}
