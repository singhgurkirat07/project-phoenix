"""
Phoenix AI — Chat Schemas
Pydantic models for chat API request/response validation.
"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


# ── Request ───────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=32000)
    agent_id: Literal["jarvis", "coder", "researcher", "planner", "writer", "browser"] = "jarvis"
    conversation_id: str | None = None
    model: str | None = None          # Override default model
    use_memory: bool = True
    use_rag: bool = True
    stream: bool = False


# ── Response ──────────────────────────────────────────────────────────

class MessageOut(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    agent_id: str | None
    tokens_used: int | None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    id: str
    conversation_id: str
    agent_id: str
    model: str
    content: str
    tool_calls: list[Any] = []
    memories_used: list[str] = []
    sources: list[str] = []
    tokens_used: int | None = None
    duration_ms: int | None = None


class ConversationOut(BaseModel):
    id: str
    title: str | None
    agent_id: str
    model: str
    summary: str | None
    tags: list[str] | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    class Config:
        from_attributes = True


# ── WebSocket Events ──────────────────────────────────────────────────

class WSMessageIn(BaseModel):
    """Message sent by client over WebSocket."""
    type: Literal["chat"] = "chat"
    payload: ChatRequest


class WSTokenEvent(BaseModel):
    """Streaming token from assistant."""
    type: Literal["token"] = "token"
    token: str
    conversation_id: str


class WSCompleteEvent(BaseModel):
    """Signals end of streaming response."""
    type: Literal["complete"] = "complete"
    conversation_id: str
    message_id: str
    agent_id: str
    model: str
    tokens_used: int | None = None
    duration_ms: int | None = None


class WSErrorEvent(BaseModel):
    """Error during streaming."""
    type: Literal["error"] = "error"
    code: str
    message: str


class WSToolConfirmEvent(BaseModel):
    """Tool requires user confirmation."""
    type: Literal["tool_confirm"] = "tool_confirm"
    tool_name: str
    tool_args: dict[str, Any]
    description: str
    destructive: bool = False
