"""
Phoenix AI — Terminal & Git Tools
Sandboxed shell execution and git repository analysis.
"""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

from app.config import get_settings
from app.tools.registry import BaseTool, ToolResult, register_tool

settings = get_settings()
WORKSPACE = Path(settings.workspace_path).resolve()

# Commands blocked regardless of user confirmation
BLOCKED_COMMANDS = {
    "rm -rf /", "rm -rf ~", ":(){ :|:& };:",  # fork bomb
    "mkfs", "dd if=/dev/zero", "chmod -R 777 /",
}


class TerminalTool(BaseTool):
    name = "terminal"
    description = "Run a shell command in the workspace directory"
    requires_confirmation = True
    destructive = True

    async def execute(self, command: str, timeout: int = 30) -> ToolResult:
        # Block dangerous commands
        for blocked in BLOCKED_COMMANDS:
            if blocked in command:
                return ToolResult(
                    success=False,
                    output=f"Command blocked for safety: {command}",
                    error="BLOCKED_COMMAND",
                )

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(WORKSPACE),
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                proc.kill()
                return ToolResult(
                    success=False,
                    output=f"Command timed out after {timeout}s",
                    error="TIMEOUT",
                )

            out = stdout.decode(errors="replace")
            err = stderr.decode(errors="replace")
            combined = out + (f"\n[stderr]\n{err}" if err else "")

            return ToolResult(
                success=proc.returncode == 0,
                output=combined.strip() or "(no output)",
                data={"return_code": proc.returncode, "stdout": out, "stderr": err},
                error=None if proc.returncode == 0 else f"Exit code {proc.returncode}",
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class GitLogTool(BaseTool):
    name = "git_log"
    description = "Show recent git commit history for a repository"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["coder"]

    async def execute(self, repo_path: str = ".", limit: int = 10) -> ToolResult:
        try:
            import git
            path = (WORKSPACE / repo_path).resolve()
            repo = git.Repo(path, search_parent_directories=True)
            commits = list(repo.iter_commits(max_count=limit))
            lines = []
            for c in commits:
                lines.append(
                    f"{c.hexsha[:8]} {c.committed_datetime.strftime('%Y-%m-%d')} "
                    f"[{c.author.name}] {c.message.strip()[:72]}"
                )
            return ToolResult(
                success=True,
                output="\n".join(lines) or "No commits found.",
                data={"commit_count": len(commits)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class GitDiffTool(BaseTool):
    name = "git_diff"
    description = "Show unstaged changes (diff) in a git repository"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["coder"]

    async def execute(self, repo_path: str = ".") -> ToolResult:
        try:
            import git
            path = (WORKSPACE / repo_path).resolve()
            repo = git.Repo(path, search_parent_directories=True)
            diff = repo.git.diff()
            if not diff:
                diff = repo.git.diff("--staged")
            return ToolResult(
                success=True,
                output=diff or "No changes found.",
                data={"has_changes": bool(diff)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class GitStatusTool(BaseTool):
    name = "git_status"
    description = "Show working tree status of a git repository"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["coder"]

    async def execute(self, repo_path: str = ".") -> ToolResult:
        try:
            import git
            path = (WORKSPACE / repo_path).resolve()
            repo = git.Repo(path, search_parent_directories=True)
            status = repo.git.status()
            return ToolResult(success=True, output=status)
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


# ── Auto-register ─────────────────────────────────────────────────────
register_tool(TerminalTool())
register_tool(GitLogTool())
register_tool(GitDiffTool())
register_tool(GitStatusTool())
