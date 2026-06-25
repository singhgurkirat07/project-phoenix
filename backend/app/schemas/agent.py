"""
Phoenix AI — Agent Schemas
"""
from pydantic import BaseModel


class AgentInfo(BaseModel):
    id: str
    name: str
    description: str
    model: str
    capabilities: list[str]
    tools: list[str]
    icon: str
    color: str


class AgentListResponse(BaseModel):
    agents: list[AgentInfo]
    active_agent: str
