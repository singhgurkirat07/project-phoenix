// ── Agents ────────────────────────────────────────────────────────────

export type AgentId = 'jarvis' | 'coder' | 'researcher' | 'planner' | 'writer' | 'browser'

export interface Agent {
  id: AgentId
  name: string
  description: string
  model: string
  capabilities: string[]
  tools: string[]
  icon: string
  color: string
}

// ── Chat / Messages ───────────────────────────────────────────────────

export type MessageRole = 'user' | 'assistant' | 'system' | 'tool'

export interface Message {
  id: string
  conversation_id: string
  role: MessageRole
  content: string
  agent_id?: string
  tokens_used?: number
  created_at: string
  isStreaming?: boolean   // client-only flag
}

export interface Conversation {
  id: string
  title: string | null
  agent_id: AgentId
  model: string
  summary: string | null
  tags: string[] | null
  is_archived: boolean
  created_at: string
  updated_at: string
  message_count: number
}

// ── WebSocket Events ──────────────────────────────────────────────────

export interface WSTokenEvent {
  type: 'token'
  token: string
  conversation_id: string
}

export interface WSCompleteEvent {
  type: 'complete'
  conversation_id: string
  message_id: string
  agent_id: string
  model: string
  tokens_used?: number
  duration_ms?: number
}

export interface WSErrorEvent {
  type: 'error'
  code: string
  message: string
}

export interface WSToolConfirmEvent {
  type: 'tool_confirm'
  tool_name: string
  tool_args: Record<string, unknown>
  description: string
  destructive: boolean
}

export type WSEvent = WSTokenEvent | WSCompleteEvent | WSErrorEvent | WSToolConfirmEvent

// ── API Requests ──────────────────────────────────────────────────────

export interface ChatRequest {
  message: string
  agent_id: AgentId
  conversation_id?: string
  model?: string
  use_memory?: boolean
  use_rag?: boolean
  stream?: boolean
}

// ── Settings ──────────────────────────────────────────────────────────

export interface ModelInfo {
  name: string
  size?: number
  modified_at?: string
}

export interface Settings {
  default_model: string
  embed_model: string
  ollama_url: string
  theme: string
  user_name: string | null
  available_models: ModelInfo[]
}

// ── System ────────────────────────────────────────────────────────────

export interface HealthStatus {
  status: 'ok' | 'degraded'
  ollama: {
    connected: boolean
    url: string
    models: string[]
  }
  version: string
  app: string
}
