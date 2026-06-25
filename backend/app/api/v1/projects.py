"""
Phoenix AI — Projects API  (Phase 4)
CRUD for projects, plus AI-powered task breakdown via Planner agent.
"""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Project, Task, Note
from app.utils import new_id, utcnow

router = APIRouter(prefix="/projects", tags=["projects"])


# ── Schemas ───────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    repo_path: str | None = None
    tags: list[str] = []


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    status: Literal["active", "paused", "completed"] | None = None
    repo_path: str | None = None
    tags: list[str] | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str | None
    status: str
    repo_path: str | None
    tags: list[str]
    task_count: int
    completed_task_count: int
    note_count: int
    created_at: str
    updated_at: str


# ── Helpers ───────────────────────────────────────────────────────────

async def _project_out(db: AsyncSession, p: Project) -> ProjectOut:
    task_count = (await db.execute(
        select(func.count(Task.id)).where(Task.project_id == p.id)
    )).scalar() or 0
    completed = (await db.execute(
        select(func.count(Task.id))
        .where(Task.project_id == p.id, Task.status == "done")
    )).scalar() or 0
    note_count = (await db.execute(
        select(func.count(Note.id)).where(Note.project_id == p.id)
    )).scalar() or 0
    return ProjectOut(
        id=p.id, name=p.name, description=p.description,
        status=p.status, repo_path=p.repo_path, tags=p.tags or [],
        task_count=task_count, completed_task_count=completed,
        note_count=note_count,
        created_at=p.created_at.isoformat(), updated_at=p.updated_at.isoformat(),
    )


# ── Routes ────────────────────────────────────────────────────────────

@router.get("", response_model=list[ProjectOut])
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Project).order_by(Project.updated_at.desc())
    )
    projects = result.scalars().all()
    return [await _project_out(db, p) for p in projects]


@router.post("", status_code=201, response_model=ProjectOut)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    p = Project(
        id=new_id(), name=body.name, description=body.description,
        repo_path=body.repo_path, tags=body.tags,
    )
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return await _project_out(db, p)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Project not found")
    return await _project_out(db, p)


@router.put("/{project_id}", response_model=ProjectOut)
async def update_project(project_id: str, body: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Project not found")
    if body.name is not None:       p.name = body.name
    if body.description is not None: p.description = body.description
    if body.status is not None:     p.status = body.status
    if body.repo_path is not None:  p.repo_path = body.repo_path
    if body.tags is not None:       p.tags = body.tags
    p.updated_at = utcnow()
    await db.commit()
    await db.refresh(p)
    return await _project_out(db, p)


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Project not found")
    await db.delete(p)
    await db.commit()
    return {"deleted": project_id}


@router.post("/{project_id}/ai-breakdown")
async def ai_task_breakdown(project_id: str, db: AsyncSession = Depends(get_db)):
    """Use the Planner agent to break a project into tasks."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Project not found")

    try:
        from app.agents import AgentContext, get_orchestrator
        from app.llm.client import get_ollama_client
        from app.utils import new_id

        context = AgentContext(
            conversation_id=new_id(),
            user_message=(
                f"Break down this project into concrete tasks:\n\n"
                f"Project: {p.name}\n"
                f"Description: {p.description or 'No description provided'}\n\n"
                f"Create 5-8 specific, actionable tasks. For each task provide:\n"
                f"- title (short, action-oriented)\n"
                f"- priority (high/medium/low)\n\n"
                f"Respond ONLY with a JSON array: "
                f'[{{"title": "...", "priority": "high"}}]'
            ),
        )
        orchestrator = get_orchestrator(get_ollama_client())
        response = await orchestrator.run(message=context.user_message, agent_id="planner", context=context)

        import json, re
        match = re.search(r'\[.*?\]', response.content, re.DOTALL)
        if not match:
            return {"tasks": [], "message": "Could not parse AI response"}

        raw_tasks = json.loads(match.group())
        created = []
        for t in raw_tasks[:8]:
            if isinstance(t, dict) and t.get("title"):
                task = Task(
                    id=new_id(),
                    project_id=project_id,
                    title=t["title"],
                    priority=t.get("priority", "medium"),
                    status="todo",
                )
                db.add(task)
                created.append({"title": task.title, "priority": task.priority})

        await db.commit()
        return {"tasks": created, "count": len(created)}
    except Exception as e:
        raise HTTPException(500, f"AI breakdown failed: {e}")
