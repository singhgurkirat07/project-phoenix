import { api } from './client'

export interface Tool {
  name: string
  description: string
  requires_confirmation: boolean
  destructive: boolean
}

export interface ToolLog {
  id: string
  tool_name: string
  status: 'success' | 'error' | 'cancelled'
  duration_ms: number | null
  conversation_id: string | null
  created_at: string
}

export const toolsApi = {
  list: () => api.get<Tool[]>('/tools'),

  execute: (toolName: string, kwargs: Record<string, unknown>, confirmed = false) =>
    api.post<{
      success: boolean
      output: string
      data: Record<string, unknown>
      error: string | null
      duration_ms: number
    }>('/tools/execute', { tool_name: toolName, kwargs, confirmed }),

  logs: (limit = 50) => api.get<ToolLog[]>(`/tools/logs?limit=${limit}`),
}
