"""
Phoenix AI — Agents API Routes
GET /api/v1/agents        — list all agents
GET /api/v1/agents/{id}   — agent details
"""
from fastapi import APIRouter, Depends

from app.agents import get_orchestrator
from app.llm.client import get_ollama_client
from app.schemas.agent import AgentInfo, AgentListResponse

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=AgentListResponse)
async def list_agents():
    """List all available agents with their capabilities."""
    orchestrator = get_orchestrator()
    agents = orchestrator.list_agents()
    return AgentListResponse(
        agents=[AgentInfo(**a.to_dict()) for a in agents],
        active_agent="jarvis",
    )


@router.get("/{agent_id}", response_model=AgentInfo)
async def get_agent(agent_id: str):
    """Get details for a specific agent."""
    orchestrator = get_orchestrator()
    agent = orchestrator.get_agent(agent_id)
    return AgentInfo(**agent.to_dict())
