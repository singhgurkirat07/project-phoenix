"""
Phoenix AI — Code Tools
Repository analysis and code inspection for the Coder agent.
"""
from __future__ import annotations

from pathlib import Path

from app.config import get_settings
from app.tools.registry import BaseTool, ToolResult, register_tool

settings = get_settings()
WORKSPACE = Path(settings.workspace_path).resolve()

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java",
    ".cpp", ".c", ".h", ".cs", ".rb", ".php", ".swift", ".kt",
    ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml",
    ".md", ".sh", ".bash", ".sql",
}


class AnalyzeRepoTool(BaseTool):
    name = "analyze_repo"
    description = "Analyze a code repository structure and produce a summary"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["coder"]

    async def execute(self, repo_path: str = ".") -> ToolResult:
        try:
            path = (WORKSPACE / repo_path).resolve()
            if not path.exists():
                return ToolResult(success=False, output=f"Path not found: {repo_path}", error="NOT_FOUND")

            stats: dict[str, int] = {}
            file_list: list[str] = []
            total_lines = 0

            for f in sorted(path.rglob("*")):
                # Skip hidden/build dirs
                parts = f.parts
                if any(p.startswith(".") or p in ("node_modules", "__pycache__", "dist", "build", ".venv") for p in parts):
                    continue
                if f.is_file() and f.suffix in CODE_EXTENSIONS:
                    ext = f.suffix
                    stats[ext] = stats.get(ext, 0) + 1
                    rel = str(f.relative_to(path))
                    file_list.append(rel)
                    try:
                        lines = len(f.read_text(errors="replace").splitlines())
                        total_lines += lines
                    except Exception:
                        pass

            # Build output
            lines_out = [f"Repository analysis: {repo_path}", ""]
            lines_out.append(f"Total code files : {len(file_list)}")
            lines_out.append(f"Total lines      : {total_lines:,}")
            lines_out.append("")
            lines_out.append("By file type:")
            for ext, count in sorted(stats.items(), key=lambda x: -x[1]):
                lines_out.append(f"  {ext:12} {count} files")
            lines_out.append("")
            lines_out.append("File tree (top 40):")
            for f in file_list[:40]:
                lines_out.append(f"  {f}")
            if len(file_list) > 40:
                lines_out.append(f"  … and {len(file_list) - 40} more")

            return ToolResult(
                success=True,
                output="\n".join(lines_out),
                data={
                    "file_count": len(file_list),
                    "total_lines": total_lines,
                    "by_extension": stats,
                    "files": file_list,
                },
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


class FindInCodeTool(BaseTool):
    name = "find_in_code"
    description = "Search for a string or pattern across all code files in the workspace"
    requires_confirmation = False
    destructive = False
    agent_whitelist = ["coder"]

    async def execute(self, pattern: str, repo_path: str = ".") -> ToolResult:
        try:
            import re
            path = (WORKSPACE / repo_path).resolve()
            matches: list[dict] = []

            for f in sorted(path.rglob("*")):
                parts = f.parts
                if any(p.startswith(".") or p in ("node_modules", "__pycache__", "dist") for p in parts):
                    continue
                if not f.is_file() or f.suffix not in CODE_EXTENSIONS:
                    continue
                try:
                    content = f.read_text(errors="replace")
                    for i, line in enumerate(content.splitlines(), 1):
                        if re.search(pattern, line, re.IGNORECASE):
                            matches.append({
                                "file": str(f.relative_to(path)),
                                "line": i,
                                "content": line.strip(),
                            })
                            if len(matches) >= 50:  # Cap results
                                break
                except Exception:
                    continue

            lines = [f"Search: '{pattern}' — {len(matches)} matches\n"]
            for m in matches:
                lines.append(f"{m['file']}:{m['line']}")
                lines.append(f"  {m['content']}")

            return ToolResult(
                success=True,
                output="\n".join(lines),
                data={"matches": matches, "count": len(matches)},
            )
        except Exception as e:
            return ToolResult(success=False, output=str(e), error=str(e))


# ── Auto-register ─────────────────────────────────────────────────────
register_tool(AnalyzeRepoTool())
register_tool(FindInCodeTool())
