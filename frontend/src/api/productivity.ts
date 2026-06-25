import { api } from './client'

// ── Types ────────────────────────────────────────────────────────────

export interface Project {
  id: string
  name: string
  description: string | null
  status: 'active' | 'paused' | 'completed'
  repo_path: string | null
  tags: string[]
  task_count: number
  completed_task_count: number
  note_count: number
  created_at: string
  updated_at: string
}

export interface Task {
  id: string
  title: string
  description: string | null
  project_id: string | null
  status: 'todo' | 'in_progress' | 'done' | 'cancelled'
  priority: 'low' | 'medium' | 'high'
  due_date: string | null
  tags: string[]
  created_at: string
  updated_at: string
}

export interface Note {
  id: string
  title: string | null
  content: string
  type: 'note' | 'journal' | 'snippet'
  project_id: string | null
  tags: string[]
  created_at: string
  updated_at: string
}

export interface Goal {
  id: string
  title: string
  description: string | null
  status: 'active' | 'completed' | 'abandoned'
  progress: number   // 0–1
  deadline: string | null
  created_at: string
  updated_at: string
}

// ── Projects ─────────────────────────────────────────────────────────

export const projectsApi = {
  list: () => api.get<Project[]>('/projects'),
  get: (id: string) => api.get<Project>(`/projects/${id}`),
  create: (b: { name: string; description?: string; repo_path?: string; tags?: string[] }) =>
    api.post<Project>('/projects', b),
  update: (id: string, b: Partial<Project>) => api.put<Project>(`/projects/${id}`, b),
  delete: (id: string) => api.delete<{ deleted: string }>(`/projects/${id}`),
  aiBreakdown: (id: string) =>
    api.post<{ tasks: { title: string; priority: string }[]; count: number }>(
      `/projects/${id}/ai-breakdown`, {}
    ),
}

// ── Tasks ─────────────────────────────────────────────────────────────

export const tasksApi = {
  list: (params?: { project_id?: string; status?: string; priority?: string }) => {
    const q = new URLSearchParams()
    if (params?.project_id) q.set('project_id', params.project_id)
    if (params?.status)     q.set('status', params.status)
    if (params?.priority)   q.set('priority', params.priority)
    return api.get<Task[]>(`/tasks${q.toString() ? '?' + q : ''}`)
  },
  create: (b: Partial<Task> & { title: string }) => api.post<Task>('/tasks', b),
  update: (id: string, b: Partial<Task>) => api.put<Task>(`/tasks/${id}`, b),
  delete: (id: string) => api.delete<{ deleted: string }>(`/tasks/${id}`),
  bulkStatus: (ids: string[], status: Task['status']) =>
    api.post<{ updated: number }>('/tasks/bulk-status', { ids, status }),
}

// ── Notes ─────────────────────────────────────────────────────────────

export const notesApi = {
  list: (params?: { type?: string; project_id?: string; q?: string }) => {
    const qs = new URLSearchParams()
    if (params?.type)       qs.set('type', params.type)
    if (params?.project_id) qs.set('project_id', params.project_id)
    if (params?.q)          qs.set('q', params.q)
    return api.get<Note[]>(`/notes${qs.toString() ? '?' + qs : ''}`)
  },
  get: (id: string) => api.get<Note>(`/notes/${id}`),
  create: (b: { title?: string; content: string; type?: string; project_id?: string; tags?: string[] }) =>
    api.post<Note>('/notes', b),
  update: (id: string, b: Partial<Note>) => api.put<Note>(`/notes/${id}`, b),
  delete: (id: string) => api.delete<{ deleted: string }>(`/notes/${id}`),
  getTodayJournal: () => api.get<Note | null>('/notes/journal/today'),
  upsertTodayJournal: (content: string, tags?: string[]) =>
    api.post<Note>('/notes/journal/today', { content, type: 'journal', tags: tags ?? [] }),
}

// ── Goals ─────────────────────────────────────────────────────────────

export const goalsApi = {
  list: () => api.get<Goal[]>('/goals'),
  listAll: () => api.get<Goal[]>('/goals/all'),
  create: (b: { title: string; description?: string; deadline?: string }) =>
    api.post<Goal>('/goals', b),
  update: (id: string, b: Partial<Goal>) => api.put<Goal>(`/goals/${id}`, b),
  delete: (id: string) => api.delete<{ deleted: string }>(`/goals/${id}`),
  aiMilestones: (id: string) =>
    api.post<{ milestones: string[]; goal_id: string }>(`/goals/${id}/ai-milestones`, {}),
}
