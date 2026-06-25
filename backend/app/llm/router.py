"""
Phoenix AI — Model Router
Selects the optimal Ollama model per agent and task type.
"""
from app.config import get_settings

settings = get_settings()

# Agent → preferred model (override default)
AGENT_MODEL_MAP: dict[str, str] = {
    "jarvis": settings.ollama_default_model,
   "coder": "deepseek-coder:6.7b",
    "researcher": settings.ollama_default_model,
    "planner": settings.ollama_default_model,
    "writer": settings.ollama_default_model,
}

# Fallback chain: if preferred model unavailable, try these
FALLBACK_MODELS = [
    "qwen3:8b",
    "llama3.1:8b",
    "llama3:8b",
    "mistral:latest",
    "gemma2:9b",
]


def get_model_for_agent(agent_id: str, override: str | None = None) -> str:
    """
    Return the model to use for a given agent.
    If override is provided, it takes precedence.
    """
    if override:
        return override
    return AGENT_MODEL_MAP.get(agent_id, settings.ollama_default_model)


async def resolve_model(
    ollama_client,
    agent_id: str,
    override: str | None = None,
) -> str:
    """
    Return a model name that is actually available locally.
    Falls back gracefully if the preferred model isn't installed.
    """
    preferred = get_model_for_agent(agent_id, override)

    available_models = await ollama_client.list_models()
    available_names = {m["name"] for m in available_models}

    # Exact match
    if preferred in available_names:
        return preferred

    # Try fallbacks
    for fallback in FALLBACK_MODELS:
        if fallback in available_names:
            return fallback

    # Last resort: return whatever is first available
    if available_models:
        return available_models[0]["name"]

    # Nothing installed — return preferred and let Ollama error
    return preferred
