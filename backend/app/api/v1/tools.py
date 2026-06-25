"""
Phoenix AI — Tools API Routes
GET  /api/v1/tools          — list all registered tools
POST /api/v1/tools/execute  — execute a tool
GET  /api/v1/tools/logs     — tool execution history
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import ToolLog
from app.tools import list_tools, ToolExecutor

settings = get_settings()
router = APIRouter(prefix="/tools", tags=["tools"])


class ExecuteRequest(BaseModel):
    tool_name: str
    kwargs: dict = {}
    conversation_id: str | None = None
    confirmed: bool = False


@router.get("")
async def get_tools():
    """List all available tools with metadata."""
    return [t.to_dict() for t in list_tools()]


@router.post("/execute")
async def execute_tool(req: ExecuteRequest, db: AsyncSession = Depends(get_db)):
    """Execute a tool by name. Returns result or confirmation request."""
    executor = ToolExecutor(db=db, workspace=settings.workspace_path)
    result = await executor.execute(
        tool_name=req.tool_name,
        kwargs=req.kwargs,
        conversation_id=req.conversation_id,
        confirmed=req.confirmed,
    )
    await db.commit()
    return result.to_dict()


@router.get("/logs")
async def get_tool_logs(limit: int = 50, db: AsyncSession = Depends(get_db)):
    """Return recent tool execution logs."""
    result = await db.execute(
        select(ToolLog)
        .order_by(ToolLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return [
        {
            "id": log.id,
            "tool_name": log.tool_name,
            "status": log.status,
            "duration_ms": log.duration_ms,
            "conversation_id": log.conversation_id,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
