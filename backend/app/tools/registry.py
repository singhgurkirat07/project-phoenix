"""
Phoenix AI — Tool Registry
Defines the BaseTool interface and @tool decorator.
All tools self-register on import.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolResult:
    """Standardised return type for every tool."""
    success: bool
    output: str                          # Human-readable output for the agent
    data: dict[str, Any] = field(default_factory=dict)  # Structured data
    error: str | None = None
    duration_ms: int = 0

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "output": self.output,
            "data": self.data,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class BaseTool(ABC):
    """All Phoenix tools inherit from this."""
    name: str = ""
    description: str = ""
    requires_confirmation: bool = False
    destructive: bool = False
    agent_whitelist: list[str] = []  # empty = all agents allowed

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        ...

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "requires_confirmation": self.requires_confirmation,
            "destructive": self.destructive,
        }


# ── Global Registry ───────────────────────────────────────────────────

_REGISTRY: dict[str, BaseTool] = {}


def register_tool(tool: BaseTool) -> None:
    _REGISTRY[tool.name] = tool


def get_tool(name: str) -> BaseTool | None:
    return _REGISTRY.get(name)


def list_tools() -> list[BaseTool]:
    return list(_REGISTRY.values())


def list_tools_for_agent(agent_id: str) -> list[BaseTool]:
    return [
        t for t in _REGISTRY.values()
        if not t.agent_whitelist or agent_id in t.agent_whitelist
    ]
