"""
Phoenix AI — Base Agent
All agents inherit from this class.
"""
from __future__ import annotations
from app.tools import ToolExecutor, list_tools
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Any
import json
from app.llm.client import OllamaClient
from app.utils import logger


@dataclass
class AgentContext:
    """Runtime context passed to every agent invocation."""
    conversation_id: str
    user_message: str
    history: list[dict[str, str]] = field(default_factory=list)
    memory_context: str = ""
    rag_context: str = ""
    model_override: str | None = None


@dataclass
class AgentResponse:
    """Structured response from an agent."""
    content: str
    agent_id: str
    model: str
    conversation_id: str
    tokens_used: int | None = None
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    memories_used: list[str] = field(default_factory=list)


class BaseAgent(ABC):
    """Abstract base class for all Phoenix agents."""

    id: str = ""
    name: str = ""
    description: str = ""
    default_model: str = "qwen3:8b"
    icon: str = "🤖"
    color: str = "#FF6B35"
    capabilities: list[str] = []
    tool_names: list[str] = []

    def __init__(self, ollama_client: OllamaClient):
        self.ollama = ollama_client
        self.tool_executor = ToolExecutor()

    def get_available_tools_prompt(self) -> str:
        lines = []

        for tool in list_tools():
            lines.append(
                f"- {tool.name}: {tool.description}"
            )

        return "\n".join(lines)
    
    

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the agent's system prompt."""
        ...

    async def try_tool_call(self, message: str):
        msg = message.lower()

        if "list files" in msg:
            return await self.tool_executor.execute(
                "list_directory",
                {},
                confirmed=True,
            )

        if msg.startswith("read "):
            path = message[5:].strip()

            return await self.tool_executor.execute(
                "read_file",
                {"path": path},
                confirmed=True,
            )

        if msg.startswith("search "):
            query = message[7:].strip()

            return await self.tool_executor.execute(
                "web_search",
                {"query": query},
                confirmed=True,
            )

        return None
    
    def build_messages(self, context: AgentContext) -> list[dict[str, str]]:
        """Build the message list for the LLM call."""
        system = self.system_prompt

        system += (
        "\n\nAvailable Tools:\n"
        + self.get_available_tools_prompt()
        + "\n\n"
        + "When you need a tool, respond exactly like:\n"
        + "TOOL_CALL: tool_name {json_args}"
        )

        # Inject memory context if available
        if context.memory_context:
            system += f"\n\n## What I remember about you:\n{context.memory_context}"

        # Inject RAG context if available
        if context.rag_context:
            system += f"\n\n## Relevant knowledge:\n{context.rag_context}"

        messages: list[dict[str, str]] = [{"role": "system", "content": system}]

        # Add conversation history (last 20 messages to stay within context)
        messages.extend(context.history[-20:])

        # Add current user message
        messages.append({"role": "user", "content": context.user_message})

        return messages

    async def run(self, context: AgentContext) -> AgentResponse:
        """Execute a single turn (non-streaming)."""
        from app.llm.router import get_model_for_agent
        model = context.model_override or get_model_for_agent(self.id)
        messages = self.build_messages(context)

        logger.info(f"Agent [{self.id}] running on model [{model}]")

        tool_result = await self.try_tool_call(
            context.user_message
        )

        if tool_result and tool_result.success:

            messages.append({
            "role": "system",
            "content": (
                f"Tool Result:\n\n"
                f"{tool_result.output}\n\n"
                f"Answer the user using this information."
            )
            })

        content = await self.ollama.chat(model=model, messages=messages, stream=False)

        # Execute tool calls returned by the LLM
        if content.startswith("TOOL_CALL:"):
            try:
                tool_text = content.replace("TOOL_CALL:", "").strip()

                tool_name, args_json = tool_text.split(" ", 1)

                tool_args = json.loads(args_json)

                tool_result = await self.tool_executor.execute(
                    tool_name,
                    tool_args,
                    confirmed=True,
                )

                messages.append(
                    {
                        "role": "assistant",
                        "content": content,
                    }
                )

                messages.append(
                    {
                        "role": "system",
                        "content": f"Tool Result:\n\n{tool_result.output}\n\nAnswer the user using this result.",
                    }
                )

                content = await self.ollama.chat(
                    model=model,
                    messages=messages,
                    stream=False,
                )

            except Exception as e:
                content = f"Tool execution failed: {e}"


        return AgentResponse(
            content=content,
            agent_id=self.id,
            model=model,
            conversation_id=context.conversation_id,
        )

    async def stream(self, context: AgentContext) -> AsyncGenerator[str, None]:
        """Execute a single turn with token streaming."""
        from app.llm.router import get_model_for_agent
        model = context.model_override or get_model_for_agent(self.id)
        messages = self.build_messages(context)

        logger.info(f"Agent [{self.id}] streaming on model [{model}]")

        gen = await self.ollama.chat(model=model, messages=messages, stream=True)
        async for token in gen:
            yield token

    def can_handle(self, task: str) -> float:
        """
        Return confidence (0–1) that this agent can handle the task.
        Override in subclasses for smarter routing.
        """
        return 0.5

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "model": self.default_model,
            "capabilities": self.capabilities,
            "tools": self.tool_names,
            "icon": self.icon,
            "color": self.color,
        }
