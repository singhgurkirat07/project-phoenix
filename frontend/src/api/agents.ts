import { api } from './client'
import type { Agent, HealthStatus, Settings } from '../types'

export const agentsApi = {
  list: () => api.get<{ agents: Agent[]; active_agent: string }>('/agents'),
  get: (id: string) => api.get<Agent>(`/agents/${id}`),
}

export const settingsApi = {
  get: () => api.get<Settings>('/settings'),
  update: (updates: Partial<Settings>) => api.put<Settings>('/settings', updates),
  health: () => api.get<HealthStatus>('/settings/health'),
}
