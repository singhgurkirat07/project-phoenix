import { create } from 'zustand'
import { memoryApi, type Memory, type MemoryStats } from '../api/memory'

type FilterType = 'all' | 'fact' | 'preference' | 'goal' | 'event'

interface MemoryStore {
  memories: Memory[]
  stats: MemoryStats | null
  searchResults: Memory[] | null
  searchQuery: string
  filterType: FilterType
  isLoading: boolean
  error: string | null

  loadMemories: (type?: string) => Promise<void>
  loadStats: () => Promise<void>
  search: (q: string) => Promise<void>
  clearSearch: () => void
  setFilterType: (t: FilterType) => void
  createMemory: (content: string, type: string, importance: number, tags: string[]) => Promise<void>
  updateMemory: (id: string, content: string, importance: number) => Promise<void>
  deleteMemory: (id: string) => Promise<void>
}

export const useMemoryStore = create<MemoryStore>((set, get) => ({
  memories: [],
  stats: null,
  searchResults: null,
  searchQuery: '',
  filterType: 'all',
  isLoading: false,
  error: null,

  loadMemories: async (type) => {
    set({ isLoading: true, error: null })
    try {
      const memories = await memoryApi.list(type === 'all' ? undefined : type)
      set({ memories })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  loadStats: async () => {
    try {
      const stats = await memoryApi.stats()
      set({ stats })
    } catch (e) {
      console.error('Failed to load memory stats', e)
    }
  },

  search: async (q) => {
    if (!q.trim()) { get().clearSearch(); return }
    set({ isLoading: true, searchQuery: q })
    try {
      const { results } = await memoryApi.search(q)
      set({ searchResults: results })
    } catch (e: any) {
      set({ error: e.message })
    } finally {
      set({ isLoading: false })
    }
  },

  clearSearch: () => set({ searchResults: null, searchQuery: '' }),

  setFilterType: (t) => {
    set({ filterType: t, searchResults: null, searchQuery: '' })
    get().loadMemories(t === 'all' ? undefined : t)
  },

  createMemory: async (content, type, importance, tags) => {
    await memoryApi.create({ content, type, importance, tags })
    await get().loadMemories()
    await get().loadStats()
  },

  updateMemory: async (id, content, importance) => {
    await memoryApi.update(id, { content, importance })
    await get().loadMemories()
  },

  deleteMemory: async (id) => {
    await memoryApi.delete(id)
    set((s) => ({ memories: s.memories.filter((m) => m.id !== id) }))
    await get().loadStats()
  },
}))
