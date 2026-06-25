"""
Phoenix AI — Chat API (Phase 3: memory + RAG wired in)
POST   /api/v1/chat
WS     /api/v1/chat/ws
GET    /api/v1/chat/conversations
GET    /api/v1/chat/conversations/{id}/messages
DELETE /api/v1/chat/conversations/{id}
"""
import asyncio
import json
import time

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import AgentContext, get_orchestrator
from app.config import get_settings
from app.database import get_db
from app.llm.client import get_ollama_client
from app.llm.router import get_model_for_agent
from app.memory import MemoryManager
from app.models import Conversation, Message
from app.rag import RAGPipeline
from app.schemas.chat import (
    ChatRequest, ChatResponse, ConversationOut, MessageOut,
    WSTokenEvent, WSCompleteEvent, WSErrorEvent,
)
from app.utils import logger, new_id, utcnow

settings = get_settings()
router = APIRouter(prefix="/chat", tags=["chat"])


# ── Context builder: memory + RAG ────────────────────────────────────

async def build_context(
    db: AsyncSession,
    message: str,
    conversation_id: str | None,
    use_memory: bool,
    use_rag: bool,
) -> tuple[list[dict], str, str, list[str]]:
    """
    Returns (history, memory_ctx, rag_ctx, sources).
    Each layer is fetched concurrently for minimum latency.
    """
    history: list[dict] = []
    if conversation_id:
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(20)
        )
        history = [
            {"role": m.role, "content": m.content}
            for m in reversed(result.scalars().all())
        ]

    # Fetch memory and RAG concurrently
    async def _get_memory() -> str:
        if not use_memory:
            return ""
        try:
            mm = MemoryManager(db, chroma_path=settings.chroma_path)
            return await mm.build_context_string(message)
        except Exception as e:
            logger.warning(f"Memory context failed (non-fatal): {e}")
            return ""

    async def _get_rag() -> tuple[str, list[str]]:
        if not use_rag:
            return "", []
        try:
            pipeline = RAGPipeline(db)
            ctx, sources = await pipeline.query_with_sources(message, k=5)
            return ctx, [s["doc_name"] for s in sources]
        except Exception as e:
            logger.warning(f"RAG context failed (non-fatal): {e}")
            return "", []

    memory_ctx, (rag_ctx, sources) = await asyncio.gather(
        _get_memory(), _get_rag()
    )
    return history, memory_ctx, rag_ctx, sources


# ── Helpers ───────────────────────────────────────────────────────────

async def get_or_create_conversation(
    db, conv_id, agent_id, model, first_message
) -> Conversation:
    if conv_id:
        result = await db.execute(
            select(Conversation).where(Conversation.id == conv_id)
        )
        conv = result.scalar_one_or_none()
        if conv:
            conv.updated_at = utcnow()
            return conv
    title = first_message[:50] + ("…" if len(first_message) > 50 else "")
    conv = Conversation(id=new_id(), title=title, agent_id=agent_id, model=model)
    db.add(conv)
    await db.flush()
    return conv


async def save_messages(db, conv_id, user_content, asst_content, agent_id, tokens=None):
    db.add(Message(id=new_id(), conversation_id=conv_id, role="user", content=user_content, agent_id=agent_id))
    asst = Message(id=new_id(), conversation_id=conv_id, role="assistant", content=asst_content, agent_id=agent_id, tokens_used=tokens)
    db.add(asst)
    await db.flush()
    return asst


async def _extract_memory_bg(conv_id, user_msg, asst_msg, db):
    try:
        mm = MemoryManager(db, chroma_path=settings.chroma_path)
        await mm.extract_from_conversation(user_msg, asst_msg, conv_id)
        await db.commit()
    except Exception as e:
        logger.warning(f"Background memory extraction failed: {e}")


# ── POST /chat ────────────────────────────────────────────────────────

@router.post("", response_model=ChatResponse)
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    start = time.perf_counter()
    model = get_model_for_agent(req.agent_id, req.model)

    history, memory_ctx, rag_ctx, sources = await build_context(
        db, req.message, req.conversation_id, req.use_memory, req.use_rag
    )

    context = AgentContext(
        conversation_id=req.conversation_id or new_id(),
        user_message=req.message,
        history=history,
        memory_context=memory_ctx,
        rag_context=rag_ctx,
        model_override=req.model,
    )

    orchestrator = get_orchestrator(get_ollama_client())
    response = await orchestrator.run(message=req.message, agent_id=req.agent_id, context=context)

    conv = await get_or_create_conversation(db, req.conversation_id, req.agent_id, model, req.message)
    asst_msg = await save_messages(db, conv.id, req.message, response.content, req.agent_id)
    await db.commit()

    if req.use_memory:
        asyncio.create_task(_extract_memory_bg(conv.id, req.message, response.content, db))

    return ChatResponse(
        id=asst_msg.id,
        conversation_id=conv.id,
        agent_id=req.agent_id,
        model=model,
        content=response.content,
        sources=sources,
        duration_ms=int((time.perf_counter() - start) * 1000),
    )


# ── WebSocket /ws ─────────────────────────────────────────────────────

@router.websocket("/ws")
async def chat_ws(websocket: WebSocket, db: AsyncSession = Depends(get_db)):
    await websocket.accept()
    logger.info("WebSocket connected")
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                req = ChatRequest(**json.loads(raw))
            except Exception as e:
                await websocket.send_json(WSErrorEvent(code="INVALID_REQUEST", message=str(e)).model_dump())
                continue

            start = time.perf_counter()
            model = get_model_for_agent(req.agent_id, req.model)
            history, memory_ctx, rag_ctx, sources = await build_context(
                db, req.message, req.conversation_id, req.use_memory, req.use_rag
            )
            conv = await get_or_create_conversation(db, req.conversation_id, req.agent_id, model, req.message)

            context = AgentContext(
                conversation_id=conv.id,
                user_message=req.message,
                history=history,
                memory_context=memory_ctx,
                rag_context=rag_ctx,
                model_override=req.model,
            )

            orchestrator = get_orchestrator(get_ollama_client())
            full_response = ""
            try:
                agent, token_gen = await orchestrator.stream(
                    message=req.message, agent_id=req.agent_id, context=context
                )
                async for token in token_gen:
                    full_response += token
                    await websocket.send_json(
                        WSTokenEvent(token=token, conversation_id=conv.id).model_dump()
                    )
            except Exception as e:
                logger.error(f"Stream error: {e}")
                await websocket.send_json(WSErrorEvent(code="STREAM_ERROR", message=str(e)).model_dump())
                continue

            asst_msg = await save_messages(db, conv.id, req.message, full_response, req.agent_id)
            await db.commit()

            if req.use_memory and full_response:
                asyncio.create_task(_extract_memory_bg(conv.id, req.message, full_response, db))

            await websocket.send_json(WSCompleteEvent(
                conversation_id=conv.id,
                message_id=asst_msg.id,
                agent_id=req.agent_id,
                model=model,
                duration_ms=int((time.perf_counter() - start) * 1000),
            ).model_dump())

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")


# ── Conversations ─────────────────────────────────────────────────────

@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(limit: int = 50, offset: int = 0, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Conversation)
        .where(Conversation.is_archived == False)
        .order_by(Conversation.updated_at.desc())
        .limit(limit).offset(offset)
    )
    out = []
    for conv in result.scalars().all():
        count = (await db.execute(
            select(func.count(Message.id)).where(Message.conversation_id == conv.id)
        )).scalar() or 0
        out.append(ConversationOut(
            id=conv.id, title=conv.title, agent_id=conv.agent_id, model=conv.model,
            summary=conv.summary, tags=conv.tags, is_archived=conv.is_archived,
            created_at=conv.created_at, updated_at=conv.updated_at, message_count=count,
        ))
    return out


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(conversation_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return result.scalars().all()


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, db: AsyncSession = Depends(get_db)):
    await db.execute(delete(Message).where(Message.conversation_id == conversation_id))
    await db.execute(delete(Conversation).where(Conversation.id == conversation_id))
    await db.commit()
    return {"deleted": conversation_id}
