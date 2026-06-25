"""
Phoenix AI — Tool Executor
Handles safe execution, confirmation checks, and persisting tool logs.
"""
from __future__ import annotations

import time
from typing import Any, TYPE_CHECKING

from app.tools.registry import get_tool, ToolResult
from app.utils import logger, new_id, utcnow

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class ToolExecutor:
    """Executes tools safely with logging and optional DB persistence."""

    def __init__(self, db: "AsyncSession | None" = None, workspace: str = "./data/workspace"):
        self.db = db
        self.workspace = workspace

    async def execute(
        self,
        tool_name: str,
        kwargs: dict[str, Any],
        conversation_id: str | None = None,
        confirmed: bool = False,
    ) -> ToolResult:
        """
        Execute a named tool.
        If tool.requires_confirmation and not confirmed → returns a special
        ToolResult with data["needs_confirmation"] = True (frontend shows dialog).
        """
        tool = get_tool(tool_name)
        if not tool:
            return ToolResult(
                success=False,
                output=f"Unknown tool: {tool_name}",
                error="TOOL_NOT_FOUND",
            )

        # Confirmation gate
        if tool.requires_confirmation and not confirmed:
            return ToolResult(
                success=False,
                output=f"Tool '{tool_name}' requires user confirmation.",
                data={
                    "needs_confirmation": True,
                    "tool_name": tool_name,
                    "tool_args": kwargs,
                    "description": tool.description,
                    "destructive": tool.destructive,
                },
            )

        start = time.perf_counter()
        try:
            result = await tool.execute(**kwargs)
        except Exception as e:
            logger.error(f"Tool [{tool_name}] raised: {e}")
            result = ToolResult(success=False, output=str(e), error=str(e))

        result.duration_ms = int((time.perf_counter() - start) * 1000)
        logger.info(
            f"Tool [{tool_name}] {'✓' if result.success else '✗'} "
            f"({result.duration_ms}ms)"
        )

        # Persist log to DB
        if self.db:
            await self._log(tool_name, kwargs, result, conversation_id)

        return result

    async def _log(
        self,
        tool_name: str,
        input_: dict,
        result: ToolResult,
        conversation_id: str | None,
    ) -> None:
        from app.models import ToolLog
        log = ToolLog(
            id=new_id(),
            conversation_id=conversation_id,
            tool_name=tool_name,
            input=input_,
            output=result.to_dict(),
            status="success" if result.success else "error",
            duration_ms=result.duration_ms,
        )
        self.db.add(log)
        try:
            await self.db.flush()
        except Exception:
            pass
