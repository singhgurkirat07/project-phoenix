"""
Phoenix AI — Tools Package
Importing this package registers all tools into the global registry.
"""
# Import order matters: each module calls register_tool() on load
from . import file_tools        # read, write, edit, list_directory, delete
from . import terminal_tools    # terminal, git_log, git_diff, git_status
from . import web_tools         # web_search, web_fetch
from . import code_tools        # analyze_repo, find_in_code

from .registry import (
    BaseTool,
    ToolResult,
    get_tool,
    list_tools,
    list_tools_for_agent,
    register_tool,
)

from .executor import ToolExecutor

__all__ = [
    "BaseTool",
    "ToolResult",
    "ToolExecutor",
    "get_tool",
    "list_tools",
    "list_tools_for_agent",
    "register_tool",
]
