import { ConversationList } from '../components/chat/ConversationList'
import { ChatWindow } from '../components/chat/ChatWindow'
import { InputBar } from '../components/chat/InputBar'

export function ChatPage() {
  return (
    <div className="flex flex-1 min-h-0">
      {/* Conversation history sidebar */}
      <ConversationList />

      {/* Main chat area */}
      <div className="flex flex-col flex-1 min-w-0">
        <ChatWindow />
        <InputBar />
      </div>
    </div>
  )
}
