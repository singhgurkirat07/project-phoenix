import { create } from 'zustand'
import type { Agent, HealthStatus, Settings } from '../types'
import { agentsApi, settingsApi } from '../api/agents'

interface SettingsStore {
  settings: Settings | null
  agents: Agent[]
  health: HealthStatus | null
  isLoading: boolean

  loadSettings: () => Promise<void>
  loadAgents: () => Promise<void>
  checkHealth: () => Promise<void>
  updateSettings: (updates: Partial<Settings>) => Promise<void>
}

export const useSettingsStore = create<SettingsStore>((set, get) => ({
  settings: null,
  agents: [],
  health: null,
  isLoading: false,

  loadSettings: async () => {
    set({ isLoading: true })
    try {
      const settings = await settingsApi.get()
      set({ settings })
    } catch (e) {
      console.error('Failed to load settings:', e)
    } finally {
      set({ isLoading: false })
    }
  },

  loadAgents: async () => {
    try {
      const { agents } = await agentsApi.list()
      set({ agents })
    } catch (e) {
      console.error('Failed to load agents:', e)
    }
  },

  checkHealth: async () => {
    try {
      const health = await settingsApi.health()
      set({ health })
    } catch (e) {
      set({
        health: {
          status: 'degraded',
          ollama: { connected: false, url: 'http://localhost:11434', models: [] },
          version: '1.0.0',
          app: 'Phoenix',
        },
      })
    }
  },

  updateSettings: async (updates) => {
    try {
      const settings = await settingsApi.update(updates)
      set({ settings })
    } catch (e) {
      console.error('Failed to update settings:', e)
    }
  },
}))
