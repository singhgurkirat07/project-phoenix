"""
Phoenix AI — Conversation Export & Search API  (Phase 5)
GET  /api/v1/chat/conversations/{id}/export   — download as markdown / JSON / txt
POST /api/v1/chat/conversations/{id}/title    — AI-generate a conversation title
GET  /api/v1/search                           — global search across all content types
"""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Conversation, Message, Memory, Note, Task, Goal, KnowledgeDoc
from app.utils import logger

router = APIRouter(tags=["search_export"])


# ── Conversation export ───────────────────────────────────────────────

@router.get("/chat/conversations/{conversation_id}/export")
async def export_conversation(
    conversation_id: str,
    format: str = Query("markdown", regex="^(markdown|json|txt)$"),
    db: AsyncSession = Depends(get_db),
):
    """Export a full conversation in markdown, JSON, or plain text."""
    # Fetch conversation
    conv_result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id)
    )
    conv = conv_result.scalar_one_or_none()
    if not conv:
        raise HTTPException(404, "Conversation not found")

    # Fetch messages
    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    messages = msg_result.scalars().all()

    if format == "json":
        data = {
            "id": conv.id,
            "title": conv.title,
            "agent_id": conv.agent_id,
            "model": conv.model,
            "created_at": conv.created_at.isoformat(),
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "agent_id": m.agent_id,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ],
        }
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="phoenix-chat-{conversation_id[:8]}.json"'},
        )

    elif format == "txt":
        lines = [
            f"Phoenix AI — Conversation Export",
            f"Title: {conv.title or 'Untitled'}",
            f"Agent: {conv.agent_id}  |  Model: {conv.model}",
            f"Date: {conv.created_at.strftime('%Y-%m-%d %H:%M')}",
            "=" * 60,
            "",
        ]
        for m in messages:
            role_label = "You" if m.role == "user" else f"Phoenix ({m.agent_id or conv.agent_id})"
            lines.append(f"[{role_label}]")
            lines.append(m.content)
            lines.append("")
        return PlainTextResponse(
            content="\n".join(lines),
            headers={"Content-Disposition": f'attachment; filename="phoenix-chat-{conversation_id[:8]}.txt"'},
        )

    else:  # markdown (default)
        lines = [
            f"# {conv.title or 'Phoenix Conversation'}",
            f"",
            f"> **Agent:** {conv.agent_id} · **Model:** `{conv.model}` · **Date:** {conv.created_at.strftime('%Y-%m-%d %H:%M')}",
            f"",
            "---",
            "",
        ]
        for m in messages:
            if m.role == "user":
                lines.append(f"## 👤 You")
                lines.append("")
                lines.append(m.content)
            elif m.role == "assistant":
                lines.append(f"## 🔥 Phoenix ({m.agent_id or conv.agent_id})")
                lines.append("")
                lines.append(m.content)
            lines.append("")
            lines.append("---")
            lines.append("")
        return PlainTextResponse(
            content="\n".join(lines),
            headers={"Content-Disposition": f'attachment; filename="phoenix-chat-{conversation_id[:8]}.md"'},
        )


# ── AI title generation ───────────────────────────────────────────────

@router.post("/chat/conversations/{conversation_id}/title")
async def generate_title(conversation_id: str, db: AsyncSession = Depends(get_db)):
    """Use AI to generate a concise, descriptive title for a conversation."""
    msg_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .where(Message.role.in_(["user", "assistant"]))
        .order_by(Message.created_at.asc())
        .limit(6)
    )
    messages = msg_result.scalars().all()
    if not messages:
        raise HTTPException(404, "Conversation not found or empty")

    try:
        from app.llm.client import get_ollama_client
        from app.llm.router import get_model_for_agent

        snippet = "\n".join(
            f"{m.role.upper()}: {m.content[:200]}" for m in messages[:4]
        )
        prompt = (
            f"Generate a short, descriptive title (max 8 words) for this conversation:\n\n"
            f"{snippet}\n\n"
            f"Respond with ONLY the title, no quotes, no explanation."
        )
        client = get_ollama_client()
        model = get_model_for_agent("jarvis")
        title = await client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
        )
        title = title.strip().strip('"\'').strip()[:80]

        # Save to DB
        conv_result = await db.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        conv = conv_result.scalar_one_or_none()
        if conv:
            conv.title = title
            await db.commit()

        return {"title": title, "conversation_id": conversation_id}
    except Exception as e:
        raise HTTPException(500, f"Title generation failed: {e}")


# ── Global search ─────────────────────────────────────────────────────

class SearchResult(BaseModel):
    type: str        # conversation | memory | note | task | goal | knowledge
    id: str
    title: str
    snippet: str
    score: float     # relevance 0-1 (simple keyword match score)
    url: str         # frontend route to navigate to


@router.get("/search", response_model=list[SearchResult])
async def global_search(
    q: str = Query(..., min_length=1, max_length=200),
    types: str = Query("all"),   # comma-separated: conversation,memory,note,task,goal,knowledge
    limit: int = Query(20, le=50),
    db: AsyncSession = Depends(get_db),
):
    """
    Global search across all content types.
    Returns ranked results with type, snippet, and navigation URL.
    """
    if not q.strip():
        return []

    active_types = set(types.split(",")) if types != "all" else {
        "conversation", "memory", "note", "task", "goal", "knowledge"
    }

    results: list[SearchResult] = []
    q_lower = q.lower()

    def _score(text: str) -> float:
        """Simple keyword relevance: fraction of query words found."""
        words = q_lower.split()
        text_lower = text.lower()
        hits = sum(1 for w in words if w in text_lower)
        return hits / max(len(words), 1)

    def _snippet(text: str, max_len: int = 120) -> str:
        """Extract a relevant snippet around the query match."""
        text = text.replace("\n", " ")
        idx = text.lower().find(q_lower.split()[0])
        if idx == -1:
            return text[:max_len] + ("…" if len(text) > max_len else "")
        start = max(0, idx - 30)
        end = min(len(text), idx + max_len)
        snippet = ("…" if start > 0 else "") + text[start:end] + ("…" if end < len(text) else "")
        return snippet

    # ── Conversations ─────────────────────────────────────────────────
    if "conversation" in active_types:
        r = await db.execute(
            select(Conversation)
            .where(
                or_(
                    Conversation.title.ilike(f"%{q}%"),
                    Conversation.summary.ilike(f"%{q}%"),
                )
            )
            .limit(10)
        )
        for conv in r.scalars().all():
            text = f"{conv.title or ''} {conv.summary or ''}"
            score = _score(text)
            if score > 0:
                results.append(SearchResult(
                    type="conversation", id=conv.id,
                    title=conv.title or "Untitled conversation",
                    snippet=_snippet(text),
                    score=score, url="/",
                ))

    # ── Memories ──────────────────────────────────────────────────────
    if "memory" in active_types:
        r = await db.execute(
            select(Memory).where(Memory.content.ilike(f"%{q}%")).limit(10)
        )
        for mem in r.scalars().all():
            score = _score(mem.content)
            if score > 0:
                results.append(SearchResult(
                    type="memory", id=mem.id,
                    title=f"{mem.type.capitalize()} memory",
                    snippet=_snippet(mem.content),
                    score=score, url="/memory",
                ))

    # ── Notes ─────────────────────────────────────────────────────────
    if "note" in active_types:
        r = await db.execute(
            select(Note)
            .where(or_(Note.title.ilike(f"%{q}%"), Note.content.ilike(f"%{q}%")))
            .limit(10)
        )
        for note in r.scalars().all():
            text = f"{note.title or ''} {note.content}"
            score = _score(text)
            if score > 0:
                results.append(SearchResult(
                    type="note", id=note.id,
                    title=note.title or "Untitled note",
                    snippet=_snippet(note.content),
                    score=score, url="/notes",
                ))

    # ── Tasks ─────────────────────────────────────────────────────────
    if "task" in active_types:
        r = await db.execute(
            select(Task)
            .where(or_(Task.title.ilike(f"%{q}%"), Task.description.ilike(f"%{q}%")))
            .limit(10)
        )
        for task in r.scalars().all():
            text = f"{task.title} {task.description or ''}"
            score = _score(text)
            if score > 0:
                results.append(SearchResult(
                    type="task", id=task.id,
                    title=task.title,
                    snippet=_snippet(text),
                    score=score, url="/tasks",
                ))

    # ── Goals ─────────────────────────────────────────────────────────
    if "goal" in active_types:
        r = await db.execute(
            select(Goal)
            .where(or_(Goal.title.ilike(f"%{q}%"), Goal.description.ilike(f"%{q}%")))
            .limit(10)
        )
        for goal in r.scalars().all():
            text = f"{goal.title} {goal.description or ''}"
            score = _score(text)
            if score > 0:
                results.append(SearchResult(
                    type="goal", id=goal.id,
                    title=goal.title,
                    snippet=_snippet(text),
                    score=score, url="/goals",
                ))

    # ── Knowledge docs ────────────────────────────────────────────────
    if "knowledge" in active_types:
        r = await db.execute(
            select(KnowledgeDoc).where(KnowledgeDoc.name.ilike(f"%{q}%")).limit(5)
        )
        for doc in r.scalars().all():
            results.append(SearchResult(
                type="knowledge", id=doc.id,
                title=doc.name,
                snippet=f"{doc.file_type.upper()} · {doc.chunk_count or 0} chunks · {doc.status}",
                score=_score(doc.name),
                url="/knowledge",
            ))

    # Sort by score descending and cap
    results.sort(key=lambda r: -r.score)
    return results[:limit]
