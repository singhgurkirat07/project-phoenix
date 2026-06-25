"""
Phoenix AI — File Tools
Safe file operations scoped to the workspace directory.
"""
from __future__ import annotations

import os
from pathlib import Path

from app.config import get_settings
from app.tools.registry import BaseTool, ToolResult, register_tool

settings = get_settings()
WORKSPACE = Path(settings.workspace_path).resolve()


def _safe_path(path: str) -> Path | None:
    """Resolve path and ensure it stays within workspace."""
    try:
        resolved = (WORKSPACE / path).resolve()
        if not str(resolved).startswith(str(WORKSPACE)):
            return None  # Path traversal attempt
        return resolved
    except Exception:
        return None


class ReadFileTool(BaseTool):
    name = "read_file"
    description = "Read the contents of a file in the workspace"
    requires_confirmation = False
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        safe = _safe_path(path)
        if not safe:
            return ToolResult(success=False, output="Invalid path.", error="INVALID_PATH")
        if not safe.exists():
            return ToolResult(success=False, output=f"File not found: {path}", error="NOT_FOUND")
        if not safe.is_file():
            return ToolResult(success=False, output=f"Not a file: {path}", error="NOT_A_FILE")

        try:
            content = safe.read_text(encoding="utf-8", errors="replace")
            lines = content.count("\n") + 1
            return ToolResult(
                success=True,
                output=content,
                data={"path": str(safe), "lines": lines, "size": safe.stat().st_size},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class WriteFileTool(BaseTool):
    name = "write_file"
    description = "Write content to a file in the workspace (creates if not exists)"
    requires_confirmation = True
    destructive = False

    async def execute(self, path: str, content: str) -> ToolResult:
        safe = _safe_path(path)
        if not safe:
            return ToolResult(success=False, output="Invalid path.", error="INVALID_PATH")

        try:
            safe.parent.mkdir(parents=True, exist_ok=True)
            safe.write_text(content, encoding="utf-8")
            return ToolResult(
                success=True,
                output=f"Written {len(content)} chars to {path}",
                data={"path": str(safe), "bytes": len(content.encode())},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class EditFileTool(BaseTool):
    name = "edit_file"
    description = "Replace a specific string in a file (find & replace)"
    requires_confirmation = True
    destructive = False

    async def execute(self, path: str, old_str: str, new_str: str) -> ToolResult:
        safe = _safe_path(path)
        if not safe:
            return ToolResult(success=False, output="Invalid path.", error="INVALID_PATH")
        if not safe.exists():
            return ToolResult(success=False, output=f"File not found: {path}", error="NOT_FOUND")

        try:
            original = safe.read_text(encoding="utf-8")
            if old_str not in original:
                return ToolResult(
                    success=False,
                    output=f"String not found in {path}",
                    error="STRING_NOT_FOUND",
                )
            updated = original.replace(old_str, new_str, 1)
            safe.write_text(updated, encoding="utf-8")
            return ToolResult(
                success=True,
                output=f"Replaced 1 occurrence in {path}",
                data={"path": str(safe)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class ListDirectoryTool(BaseTool):
    name = "list_directory"
    description = "List files and folders in a workspace directory"
    requires_confirmation = False
    destructive = False

    async def execute(self, path: str = ".") -> ToolResult:
        safe = _safe_path(path)
        if not safe:
            return ToolResult(success=False, output="Invalid path.", error="INVALID_PATH")
        if not safe.exists():
            return ToolResult(success=False, output=f"Directory not found: {path}", error="NOT_FOUND")

        try:
            items = []
            for item in sorted(safe.iterdir()):
                items.append({
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else None,
                })
            lines = "\n".join(
                f"{'📁' if i['type']=='dir' else '📄'} {i['name']}" +
                (f"  ({i['size']} B)" if i['size'] is not None else "")
                for i in items
            )
            return ToolResult(
                success=True,
                output=lines or "(empty directory)",
                data={"items": items, "count": len(items)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class DeleteFileTool(BaseTool):
    name = "delete_file"
    description = "Permanently delete a file from the workspace"
    requires_confirmation = True
    destructive = True

    async def execute(self, path: str) -> ToolResult:
        safe = _safe_path(path)
        if not safe:
            return ToolResult(success=False, output="Invalid path.", error="INVALID_PATH")
        if not safe.exists():
            return ToolResult(success=False, output=f"File not found: {path}", error="NOT_FOUND")

        try:
            safe.unlink()
            return ToolResult(success=True, output=f"Deleted: {path}")
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


# ── Auto-register ─────────────────────────────────────────────────────
register_tool(ReadFileTool())
register_tool(WriteFileTool())
register_tool(EditFileTool())
register_tool(ListDirectoryTool())
register_tool(DeleteFileTool())
