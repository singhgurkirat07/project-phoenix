"""
Phoenix AI — Agent Orchestrator (Phase 7: Browser agent added)
"""
from __future__ import annotations
from collections.abc import AsyncGenerator
from app.agents.base import AgentContext, AgentResponse, BaseAgent
from app.agents.jarvis import JarvisAgent
from app.agents.coder import CoderAgent
from app.agents.specialists import ResearcherAgent, PlannerAgent, WriterAgent
from app.agents.browser_agent import BrowserAgent
from app.llm.client import OllamaClient
from app.utils import AgentNotFoundError, logger


class AgentOrchestrator:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama = ollama_client
        self._agents: dict[str, BaseAgent] = {}
        self._register_all()

    def _register_all(self) -> None:
        agents = [
            JarvisAgent(self.ollama),
            CoderAgent(self.ollama),
            ResearcherAgent(self.ollama),
            PlannerAgent(self.ollama),
            WriterAgent(self.ollama),
            BrowserAgent(self.ollama),
        ]
        for agent in agents:
            self._agents[agent.id] = agent
            logger.debug(f"Registered agent: {agent.id}")

    def get_agent(self, agent_id: str) -> BaseAgent:
        agent = self._agents.get(agent_id)
        if not agent:
            raise AgentNotFoundError(agent_id)
        return agent

    def list_agents(self) -> list[BaseAgent]:
        return list(self._agents.values())

    def route(self, message: str, preferred_agent_id: str = "jarvis") -> BaseAgent:
        preferred = self._agents.get(preferred_agent_id)
        if preferred:
            confidence = preferred.can_handle(message)
            if confidence >= 0.6:
                return preferred
        scores = {aid: a.can_handle(message) for aid, a in self._agents.items()}
        best_id = max(scores, key=lambda k: scores[k])
        best_agent = self._agents[best_id]
        if best_id != preferred_agent_id:
            logger.info(f"Routing [{preferred_agent_id}] → [{best_id}] ({scores[best_id]:.2f})")
        return best_agent

    async def run(self, message: str, agent_id: str = "jarvis",
                  context: AgentContext | None = None, auto_route: bool = False) -> AgentResponse:
        if auto_route:
            agent = self.route(message, agent_id)
        else:
            agent = self.get_agent(agent_id)
        if context is None:
            from app.utils import new_id
            context = AgentContext(conversation_id=new_id(), user_message=message)
        return await agent.run(context)

    async def stream(self, message: str, agent_id: str = "jarvis",
                     context: AgentContext | None = None, auto_route: bool = False
                     ) -> tuple[BaseAgent, AsyncGenerator[str, None]]:
        if auto_route:
            agent = self.route(message, agent_id)
        else:
            agent = self.get_agent(agent_id)
        if context is None:
            from app.utils import new_id
            context = AgentContext(conversation_id=new_id(), user_message=message)
        return agent, agent.stream(context)


_orchestrator: AgentOrchestrator | None = None

def get_orchestrator(ollama_client: OllamaClient | None = None) -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        if ollama_client is None:
            from app.llm.client import get_ollama_client
            ollama_client = get_ollama_client()
        _orchestrator = AgentOrchestrator(ollama_client)
    return _orchestrator
