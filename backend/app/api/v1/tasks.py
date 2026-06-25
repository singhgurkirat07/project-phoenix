"""
Phoenix AI — Tasks API  (Phase 4)
Full CRUD with filtering by project/status/priority, bulk status update.
"""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Task
from app.utils import new_id, utcnow

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ── Schemas ───────────────────────────────────────────────────────────

class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    project_id: str | None = None
    status: Literal["todo", "in_progress", "done", "cancelled"] = "todo"
    priority: Literal["low", "medium", "high"] = "medium"
    due_date: datetime | None = None
    tags: list[str] = []


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: Literal["todo", "in_progress", "done", "cancelled"] | None = None
    priority: Literal["low", "medium", "high"] | None = None
    due_date: datetime | None = None
    tags: list[str] | None = None
    project_id: str | None = None


class TaskOut(BaseModel):
    id: str
    title: str
    description: str | None
    project_id: str | None
    status: str
    priority: str
    due_date: str | None
    tags: list[str]
    created_at: str
    updated_at: str


class BulkStatusUpdate(BaseModel):
    ids: list[str]
    status: Literal["todo", "in_progress", "done", "cancelled"]


# ── Helpers ───────────────────────────────────────────────────────────

def _task_out(t: Task) -> TaskOut:
    return TaskOut(
        id=t.id, title=t.title, description=t.description,
        project_id=t.project_id, status=t.status, priority=t.priority,
        due_date=t.due_date.isoformat() if t.due_date else None,
        tags=t.tags or [],
        created_at=t.created_at.isoformat(),
        updated_at=t.updated_at.isoformat(),
    )


# ── Routes ────────────────────────────────────────────────────────────

@router.get("", response_model=list[TaskOut])
async def list_tasks(
    project_id: str | None = Query(None),
    status: str | None = Query(None),
    priority: str | None = Query(None),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    q = select(Task).order_by(
        Task.status.asc(),          # todo before done
        Task.priority.desc(),       # high before low (crude but works for strings)
        Task.created_at.desc(),
    )
    if project_id:  q = q.where(Task.project_id == project_id)
    if status:      q = q.where(Task.status == status)
    if priority:    q = q.where(Task.priority == priority)
    q = q.limit(limit)
    result = await db.execute(q)
    return [_task_out(t) for t in result.scalars().all()]


@router.post("", status_code=201, response_model=TaskOut)
async def create_task(body: TaskCreate, db: AsyncSession = Depends(get_db)):
    t = Task(
        id=new_id(), title=body.title, description=body.description,
        project_id=body.project_id, status=body.status, priority=body.priority,
        due_date=body.due_date, tags=body.tags,
    )
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return _task_out(t)


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(404, "Task not found")
    return _task_out(t)


@router.put("/{task_id}", response_model=TaskOut)
async def update_task(task_id: str, body: TaskUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(404, "Task not found")
    if body.title is not None:       t.title = body.title
    if body.description is not None: t.description = body.description
    if body.status is not None:      t.status = body.status
    if body.priority is not None:    t.priority = body.priority
    if body.due_date is not None:    t.due_date = body.due_date
    if body.tags is not None:        t.tags = body.tags
    if body.project_id is not None:  t.project_id = body.project_id
    t.updated_at = utcnow()
    await db.commit()
    await db.refresh(t)
    return _task_out(t)


@router.delete("/{task_id}")
async def delete_task(task_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id == task_id))
    t = result.scalar_one_or_none()
    if not t:
        raise HTTPException(404, "Task not found")
    await db.delete(t)
    await db.commit()
    return {"deleted": task_id}


@router.post("/bulk-status")
async def bulk_update_status(body: BulkStatusUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Task).where(Task.id.in_(body.ids)))
    tasks = result.scalars().all()
    for t in tasks:
        t.status = body.status
        t.updated_at = utcnow()
    await db.commit()
    return {"updated": len(tasks), "status": body.status}
