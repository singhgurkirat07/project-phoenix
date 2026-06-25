import { api } from './client'
import type { ChatRequest, Conversation, Message } from '../types'

export const chatApi = {
  sendMessage: (req: ChatRequest) =>
    api.post<{ id: string; conversation_id: string; content: string; agent_id: string; model: string }>('/chat', req),

  getConversations: () =>
    api.get<Conversation[]>('/chat/conversations'),

  getMessages: (conversationId: string) =>
    api.get<Message[]>(`/chat/conversations/${conversationId}/messages`),
}
