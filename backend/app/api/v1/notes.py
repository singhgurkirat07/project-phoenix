"""
Phoenix AI — Notes API  (Phase 4)
Full CRUD for notes, journal entries, and code snippets.
Includes today's journal endpoint and note search.
"""
from datetime import datetime, timezone, date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Note
from app.utils import new_id, utcnow

router = APIRouter(prefix="/notes", tags=["notes"])


# ── Schemas ───────────────────────────────────────────────────────────

class NoteCreate(BaseModel):
    title: str | None = None
    content: str
    type: Literal["note", "journal", "snippet"] = "note"
    project_id: str | None = None
    tags: list[str] = []


class NoteUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    type: Literal["note", "journal", "snippet"] | None = None
    tags: list[str] | None = None
    project_id: str | None = None


class NoteOut(BaseModel):
    id: str
    title: str | None
    content: str
    type: str
    project_id: str | None
    tags: list[str]
    created_at: str
    updated_at: str


# ── Helpers ───────────────────────────────────────────────────────────

def _note_out(n: Note) -> NoteOut:
    return NoteOut(
        id=n.id, title=n.title, content=n.content,
        type=n.type, project_id=n.project_id, tags=n.tags or [],
        created_at=n.created_at.isoformat(), updated_at=n.updated_at.isoformat(),
    )


# ── Routes ────────────────────────────────────────────────────────────

@router.get("", response_model=list[NoteOut])
async def list_notes(
    type: str | None = Query(None),
    project_id: str | None = Query(None),
    q: str | None = Query(None),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    query = select(Note).order_by(Note.updated_at.desc())
    if type:       query = query.where(Note.type == type)
    if project_id: query = query.where(Note.project_id == project_id)
    if q:
        query = query.where(
            or_(Note.title.ilike(f"%{q}%"), Note.content.ilike(f"%{q}%"))
        )
    query = query.limit(limit)
    result = await db.execute(query)
    return [_note_out(n) for n in result.scalars().all()]


@router.post("", status_code=201, response_model=NoteOut)
async def create_note(body: NoteCreate, db: AsyncSession = Depends(get_db)):
    n = Note(
        id=new_id(), title=body.title, content=body.content,
        type=body.type, project_id=body.project_id, tags=body.tags,
    )
    db.add(n)
    await db.commit()
    await db.refresh(n)
    return _note_out(n)


@router.get("/journal/today", response_model=NoteOut | None)
async def get_today_journal(db: AsyncSession = Depends(get_db)):
    """Get or return None for today's journal entry."""
    today = date.today().isoformat()
    result = await db.execute(
        select(Note)
        .where(Note.type == "journal")
        .where(Note.title == today)
        .order_by(Note.created_at.desc())
        .limit(1)
    )
    n = result.scalar_one_or_none()
    return _note_out(n) if n else None


@router.post("/journal/today", response_model=NoteOut)
async def upsert_today_journal(body: NoteCreate, db: AsyncSession = Depends(get_db)):
    """Create or update today's journal entry."""
    today = date.today().isoformat()
    result = await db.execute(
        select(Note).where(Note.type == "journal").where(Note.title == today)
    )
    n = result.scalar_one_or_none()
    if n:
        n.content = body.content
        n.tags = body.tags or n.tags
        n.updated_at = utcnow()
    else:
        n = Note(
            id=new_id(), title=today, content=body.content,
            type="journal", tags=body.tags,
        )
        db.add(n)
    await db.commit()
    await db.refresh(n)
    return _note_out(n)


@router.get("/{note_id}", response_model=NoteOut)
async def get_note(note_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id))
    n = result.scalar_one_or_none()
    if not n:
        raise HTTPException(404, "Note not found")
    return _note_out(n)


@router.put("/{note_id}", response_model=NoteOut)
async def update_note(note_id: str, body: NoteUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id))
    n = result.scalar_one_or_none()
    if not n:
        raise HTTPException(404, "Note not found")
    if body.title is not None:      n.title = body.title
    if body.content is not None:    n.content = body.content
    if body.type is not None:       n.type = body.type
    if body.tags is not None:       n.tags = body.tags
    if body.project_id is not None: n.project_id = body.project_id
    n.updated_at = utcnow()
    await db.commit()
    await db.refresh(n)
    return _note_out(n)


@router.delete("/{note_id}")
async def delete_note(note_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Note).where(Note.id == note_id))
    n = result.scalar_one_or_none()
    if not n:
        raise HTTPException(404, "Note not found")
    await db.delete(n)
    await db.commit()
    return {"deleted": note_id}
