import { create } from 'zustand'
import type { AgentId, Conversation, Message, WSEvent } from '../types'
import { chatApi } from '../api/chat'

const WS_URL = `ws://${window.location.hostname}:8000/api/v1/chat/ws`

interface ChatStore {
  // ── State ──────────────────────────────────────────────────────────
  conversations: Conversation[]
  activeConversationId: string | null
  messages: Record<string, Message[]>       // keyed by conversation_id
  streamingContent: string                  // current streaming buffer
  isStreaming: boolean
  isConnected: boolean
  activeAgent: AgentId
  error: string | null

  // ── WebSocket ──────────────────────────────────────────────────────
  ws: WebSocket | null
  connectWS: () => void
  disconnectWS: () => void

  // ── Actions ────────────────────────────────────────────────────────
  setActiveAgent: (id: AgentId) => void
  setActiveConversation: (id: string | null) => void
  loadConversations: () => Promise<void>
  loadMessages: (conversationId: string) => Promise<void>
  sendMessage: (content: string) => void
  clearError: () => void
  startNewConversation: () => void
}

export const useChatStore = create<ChatStore>((set, get) => ({
  conversations: [],
  activeConversationId: null,
  messages: {},
  streamingContent: '',
  isStreaming: false,
  isConnected: false,
  activeAgent: 'jarvis',
  error: null,
  ws: null,

  // ── WebSocket ──────────────────────────────────────────────────────

  connectWS: () => {
    const existing = get().ws
    if (existing?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(WS_URL)

    ws.onopen = () => {
      set({ isConnected: true, ws, error: null })
    }

    ws.onclose = () => {
      set({ isConnected: false, ws: null })
      // Auto-reconnect after 3 seconds
      setTimeout(() => get().connectWS(), 3000)
    }

    ws.onerror = () => {
      set({ error: 'Connection lost. Reconnecting…' })
    }

    ws.onmessage = (event) => {
      try {
        const data: WSEvent = JSON.parse(event.data)
        handleWSEvent(data, set, get)
      } catch (e) {
        console.error('Failed to parse WS message:', e)
      }
    }

    set({ ws })
  },

  disconnectWS: () => {
    get().ws?.close()
    set({ ws: null, isConnected: false })
  },

  // ── Actions ────────────────────────────────────────────────────────

  setActiveAgent: (id) => set({ activeAgent: id }),

  setActiveConversation: (id) => {
    set({ activeConversationId: id })
    if (id && !get().messages[id]) {
      get().loadMessages(id)
    }
  },

  startNewConversation: () => {
    set({ activeConversationId: null, streamingContent: '' })
  },

  loadConversations: async () => {
    try {
      const conversations = await chatApi.getConversations()
      set({ conversations })
    } catch (e) {
      console.error('Failed to load conversations:', e)
    }
  },

  loadMessages: async (conversationId) => {
    try {
      const messages = await chatApi.getMessages(conversationId)
      set((s) => ({
        messages: { ...s.messages, [conversationId]: messages },
      }))
    } catch (e) {
      console.error('Failed to load messages:', e)
    }
  },

  sendMessage: (content) => {
    const { ws, isConnected, activeAgent, activeConversationId } = get()

    if (!isConnected || !ws) {
      set({ error: 'Not connected to Phoenix. Reconnecting…' })
      get().connectWS()
      return
    }

    // Optimistically add user message to UI
    const tempId = `temp-${Date.now()}`
    const convId = activeConversationId || tempId
    const userMsg: Message = {
      id: tempId,
      conversation_id: convId,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    }

    set((s) => ({
      messages: {
        ...s.messages,
        [convId]: [...(s.messages[convId] || []), userMsg],
      },
      streamingContent: '',
      isStreaming: true,
      error: null,
    }))

    // Send via WebSocket
    ws.send(JSON.stringify({
      message: content,
      agent_id: activeAgent,
      conversation_id: activeConversationId,
      stream: true,
    }))
  },

  clearError: () => set({ error: null }),
}))

// ── WebSocket Event Handler ───────────────────────────────────────────

function handleWSEvent(
  event: WSEvent,
  set: (partial: Partial<ChatStore> | ((s: ChatStore) => Partial<ChatStore>)) => void,
  get: () => ChatStore,
) {
  switch (event.type) {
    case 'token': {
      set((s) => ({ streamingContent: s.streamingContent + event.token }))

      // If this is a new conversation, update the active conversation ID
      if (!get().activeConversationId && event.conversation_id) {
        set({ activeConversationId: event.conversation_id })
      }
      break
    }

    case 'complete': {
      const { streamingContent, messages, conversations } = get()
      const convId = event.conversation_id

      // Add completed assistant message
      const assistantMsg: Message = {
        id: event.message_id,
        conversation_id: convId,
        role: 'assistant',
        content: streamingContent,
        agent_id: event.agent_id,
        tokens_used: event.tokens_used,
        created_at: new Date().toISOString(),
      }

      // Get existing messages, removing temp entries for this convo
      const existingMsgs = (messages[convId] || []).filter(
        (m) => !m.id.startsWith('temp-')
      )

      set((s) => ({
        isStreaming: false,
        streamingContent: '',
        activeConversationId: convId,
        messages: {
          ...s.messages,
          [convId]: [...existingMsgs, assistantMsg],
        },
      }))

      // Refresh conversations list to show new/updated conversation
      get().loadConversations()
      break
    }

    case 'error': {
      set({ isStreaming: false, streamingContent: '', error: event.message })
      break
    }
  }
}
