"""
Phoenix AI — Goals API  (Phase 4)
CRUD for goals with progress tracking and AI milestone generation.
"""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Goal
from app.utils import new_id, utcnow

router = APIRouter(prefix="/goals", tags=["goals"])


# ── Schemas ───────────────────────────────────────────────────────────

class GoalCreate(BaseModel):
    title: str
    description: str | None = None
    deadline: datetime | None = None


class GoalUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: Literal["active", "completed", "abandoned"] | None = None
    progress: float | None = None   # 0.0 – 1.0
    deadline: datetime | None = None


class GoalOut(BaseModel):
    id: str
    title: str
    description: str | None
    status: str
    progress: float
    deadline: str | None
    created_at: str
    updated_at: str


# ── Helpers ───────────────────────────────────────────────────────────

def _goal_out(g: Goal) -> GoalOut:
    return GoalOut(
        id=g.id, title=g.title, description=g.description,
        status=g.status, progress=g.progress,
        deadline=g.deadline.isoformat() if g.deadline else None,
        created_at=g.created_at.isoformat(), updated_at=g.updated_at.isoformat(),
    )


# ── Routes ────────────────────────────────────────────────────────────

@router.get("", response_model=list[GoalOut])
async def list_goals(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Goal)
        .where(Goal.status == "active")
        .order_by(Goal.created_at.desc())
    )
    return [_goal_out(g) for g in result.scalars().all()]


@router.get("/all", response_model=list[GoalOut])
async def list_all_goals(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Goal).order_by(Goal.created_at.desc()))
    return [_goal_out(g) for g in result.scalars().all()]


@router.post("", status_code=201, response_model=GoalOut)
async def create_goal(body: GoalCreate, db: AsyncSession = Depends(get_db)):
    g = Goal(id=new_id(), title=body.title, description=body.description, deadline=body.deadline)
    db.add(g)
    await db.commit()
    await db.refresh(g)
    return _goal_out(g)


@router.get("/{goal_id}", response_model=GoalOut)
async def get_goal(goal_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Goal).where(Goal.id == goal_id))
    g = result.scalar_one_or_none()
    if not g:
        raise HTTPException(404, "Goal not found")
    return _goal_out(g)


@router.put("/{goal_id}", response_model=GoalOut)
async def update_goal(goal_id: str, body: GoalUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Goal).where(Goal.id == goal_id))
    g = result.scalar_one_or_none()
    if not g:
        raise HTTPException(404, "Goal not found")
    if body.title is not None:       g.title = body.title
    if body.description is not None: g.description = body.description
    if body.status is not None:      g.status = body.status
    if body.progress is not None:    g.progress = max(0.0, min(1.0, body.progress))
    if body.deadline is not None:    g.deadline = body.deadline
    g.updated_at = utcnow()
    await db.commit()
    await db.refresh(g)
    return _goal_out(g)


@router.delete("/{goal_id}")
async def delete_goal(goal_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Goal).where(Goal.id == goal_id))
    g = result.scalar_one_or_none()
    if not g:
        raise HTTPException(404, "Goal not found")
    await db.delete(g)
    await db.commit()
    return {"deleted": goal_id}


@router.post("/{goal_id}/ai-milestones")
async def ai_milestones(goal_id: str, db: AsyncSession = Depends(get_db)):
    """Use the Planner agent to suggest milestones for a goal."""
    result = await db.execute(select(Goal).where(Goal.id == goal_id))
    g = result.scalar_one_or_none()
    if not g:
        raise HTTPException(404, "Goal not found")

    try:
        from app.agents import AgentContext, get_orchestrator
        from app.llm.client import get_ollama_client

        context = AgentContext(
            conversation_id=new_id(),
            user_message=(
                f"Suggest 4-6 clear milestones to achieve this goal:\n\n"
                f"Goal: {g.title}\n"
                f"Description: {g.description or 'No description'}\n\n"
                f"Each milestone should be specific, measurable, and ordered.\n"
                f"Respond ONLY with a JSON array of strings: "
                f'["milestone 1", "milestone 2", ...]'
            ),
        )
        orchestrator = get_orchestrator(get_ollama_client())
        response = await orchestrator.run(
            message=context.user_message, agent_id="planner", context=context
        )
        import json, re
        match = re.search(r'\[.*?\]', response.content, re.DOTALL)
        milestones = json.loads(match.group()) if match else []
        return {"milestones": milestones[:6], "goal_id": goal_id}
    except Exception as e:
        raise HTTPException(500, f"AI milestones failed: {e}")
