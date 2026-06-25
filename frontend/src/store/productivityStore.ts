import { create } from 'zustand'
import {
  projectsApi, tasksApi, notesApi, goalsApi,
  type Project, type Task, type Note, type Goal,
} from '../api/productivity'

interface ProductivityStore {
  // ── State ──────────────────────────────────────────────────────────
  projects: Project[]
  tasks: Task[]
  notes: Note[]
  goals: Goal[]
  activeProjectId: string | null
  isLoading: boolean
  error: string | null

  // ── Projects ───────────────────────────────────────────────────────
  loadProjects: () => Promise<void>
  createProject: (name: string, description?: string, repoPath?: string, tags?: string[]) => Promise<Project>
  updateProject: (id: string, patch: Partial<Project>) => Promise<void>
  deleteProject: (id: string) => Promise<void>
  setActiveProject: (id: string | null) => void
  aiBreakdown: (id: string) => Promise<{ title: string; priority: string }[]>

  // ── Tasks ──────────────────────────────────────────────────────────
  loadTasks: (projectId?: string) => Promise<void>
  createTask: (title: string, projectId?: string, priority?: Task['priority']) => Promise<Task>
  updateTask: (id: string, patch: Partial<Task>) => Promise<void>
  deleteTask: (id: string) => Promise<void>
  toggleTaskDone: (id: string, currentStatus: Task['status']) => Promise<void>

  // ── Notes ──────────────────────────────────────────────────────────
  loadNotes: (type?: string, projectId?: string) => Promise<void>
  createNote: (content: string, title?: string, type?: Note['type'], projectId?: string, tags?: string[]) => Promise<Note>
  updateNote: (id: string, patch: Partial<Note>) => Promise<void>
  deleteNote: (id: string) => Promise<void>

  // ── Goals ──────────────────────────────────────────────────────────
  loadGoals: () => Promise<void>
  createGoal: (title: string, description?: string, deadline?: string) => Promise<Goal>
  updateGoal: (id: string, patch: Partial<Goal>) => Promise<void>
  deleteGoal: (id: string) => Promise<void>
  setGoalProgress: (id: string, progress: number) => Promise<void>
  aiMilestones: (id: string) => Promise<string[]>

  clearError: () => void
}

export const useProductivityStore = create<ProductivityStore>((set, get) => ({
  projects: [],
  tasks: [],
  notes: [],
  goals: [],
  activeProjectId: null,
  isLoading: false,
  error: null,

  // ── Projects ───────────────────────────────────────────────────────

  loadProjects: async () => {
    set({ isLoading: true, error: null })
    try {
      const projects = await projectsApi.list()
      set({ projects })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  createProject: async (name, description, repoPath, tags = []) => {
    const p = await projectsApi.create({ name, description, repo_path: repoPath, tags })
    set((s) => ({ projects: [p, ...s.projects] }))
    return p
  },

  updateProject: async (id, patch) => {
    const updated = await projectsApi.update(id, patch)
    set((s) => ({ projects: s.projects.map((p) => p.id === id ? updated : p) }))
  },

  deleteProject: async (id) => {
    await projectsApi.delete(id)
    set((s) => ({
      projects: s.projects.filter((p) => p.id !== id),
      activeProjectId: s.activeProjectId === id ? null : s.activeProjectId,
    }))
  },

  setActiveProject: (id) => {
    set({ activeProjectId: id })
    if (id) get().loadTasks(id)
  },

  aiBreakdown: async (id) => {
    const result = await projectsApi.aiBreakdown(id)
    // Reload tasks after AI creates them
    await get().loadTasks(id)
    return result.tasks
  },

  // ── Tasks ──────────────────────────────────────────────────────────

  loadTasks: async (projectId) => {
    set({ isLoading: true })
    try {
      const tasks = await tasksApi.list(projectId ? { project_id: projectId } : undefined)
      set({ tasks })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  createTask: async (title, projectId, priority = 'medium') => {
    const t = await tasksApi.create({ title, project_id: projectId, priority })
    set((s) => ({ tasks: [t, ...s.tasks] }))
    return t
  },

  updateTask: async (id, patch) => {
    const updated = await tasksApi.update(id, patch)
    set((s) => ({ tasks: s.tasks.map((t) => t.id === id ? updated : t) }))
  },

  deleteTask: async (id) => {
    await tasksApi.delete(id)
    set((s) => ({ tasks: s.tasks.filter((t) => t.id !== id) }))
  },

  toggleTaskDone: async (id, currentStatus) => {
    const newStatus = currentStatus === 'done' ? 'todo' : 'done'
    await get().updateTask(id, { status: newStatus })
  },

  // ── Notes ──────────────────────────────────────────────────────────

  loadNotes: async (type, projectId) => {
    set({ isLoading: true })
    try {
      const notes = await notesApi.list({ type, project_id: projectId })
      set({ notes })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  createNote: async (content, title, type = 'note', projectId, tags = []) => {
    const n = await notesApi.create({ content, title, type, project_id: projectId, tags })
    set((s) => ({ notes: [n, ...s.notes] }))
    return n
  },

  updateNote: async (id, patch) => {
    const updated = await notesApi.update(id, patch)
    set((s) => ({ notes: s.notes.map((n) => n.id === id ? updated : n) }))
  },

  deleteNote: async (id) => {
    await notesApi.delete(id)
    set((s) => ({ notes: s.notes.filter((n) => n.id !== id) }))
  },

  // ── Goals ──────────────────────────────────────────────────────────

  loadGoals: async () => {
    set({ isLoading: true })
    try {
      const goals = await goalsApi.listAll()
      set({ goals })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  createGoal: async (title, description, deadline) => {
    const g = await goalsApi.create({ title, description, deadline })
    set((s) => ({ goals: [g, ...s.goals] }))
    return g
  },

  updateGoal: async (id, patch) => {
    const updated = await goalsApi.update(id, patch)
    set((s) => ({ goals: s.goals.map((g) => g.id === id ? updated : g) }))
  },

  deleteGoal: async (id) => {
    await goalsApi.delete(id)
    set((s) => ({ goals: s.goals.filter((g) => g.id !== id) }))
  },

  setGoalProgress: async (id, progress) => {
    await get().updateGoal(id, { progress })
  },

  aiMilestones: async (id) => {
    const result = await goalsApi.aiMilestones(id)
    return result.milestones
  },

  clearError: () => set({ error: null }),
}))
