"""
Phoenix AI — Memory API Routes
GET    /api/v1/memory              — list memories (paginated + filtered)
POST   /api/v1/memory              — create memory manually
GET    /api/v1/memory/search       — semantic search
GET    /api/v1/memory/stats        — counts and stats
GET    /api/v1/memory/{id}         — get single memory
PUT    /api/v1/memory/{id}         — update memory
DELETE /api/v1/memory/{id}         — delete memory
POST   /api/v1/memory/extract      — manual extract from text
"""
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.memory import MemoryManager
from app.utils import new_id

settings = get_settings()
router = APIRouter(prefix="/memory", tags=["memory"])


# ── Schemas ───────────────────────────────────────────────────────────

class MemoryCreate(BaseModel):
    content: str
    type: Literal["fact", "preference", "goal", "event"] = "fact"
    importance: float = 0.5
    tags: list[str] = []


class MemoryUpdate(BaseModel):
    content: str | None = None
    importance: float | None = None


class ExtractRequest(BaseModel):
    user_message: str
    assistant_response: str
    conversation_id: str | None = None


# ── Routes ────────────────────────────────────────────────────────────

@router.get("")
async def list_memories(
    type: str | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    return await mm.get_all(memory_type=type, limit=limit, offset=offset)


@router.post("", status_code=201)
async def create_memory(body: MemoryCreate, db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    mem_id = await mm.save(
        content=body.content,
        memory_type=body.type,
        importance=body.importance,
        tags=body.tags,
    )
    await db.commit()
    return {"id": mem_id, "created": True}


@router.get("/search")
async def search_memories(
    q: str = Query(..., min_length=1),
    k: int = Query(10, le=50),
    db: AsyncSession = Depends(get_db),
):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    results = await mm.search(q, k=k)
    return {"query": q, "results": results, "count": len(results)}


@router.get("/stats")
async def memory_stats(db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    return await mm.get_stats()


@router.get("/{memory_id}")
async def get_memory(memory_id: str, db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    mem = await mm.get_by_id(memory_id)
    if not mem:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Memory not found")
    return mem


@router.put("/{memory_id}")
async def update_memory(memory_id: str, body: MemoryUpdate, db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    ok = await mm.update(memory_id, content=body.content, importance=body.importance)
    await db.commit()
    if not ok:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"updated": True}


@router.delete("/{memory_id}")
async def delete_memory(memory_id: str, db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    ok = await mm.delete(memory_id)
    await db.commit()
    if not ok:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"deleted": memory_id}


@router.post("/extract")
async def extract_memories(body: ExtractRequest, db: AsyncSession = Depends(get_db)):
    mm = MemoryManager(db, chroma_path=settings.chroma_path)
    ids = await mm.extract_from_conversation(
        body.user_message,
        body.assistant_response,
        body.conversation_id or "manual",
    )
    await db.commit()
    return {"extracted": len(ids), "ids": ids}
