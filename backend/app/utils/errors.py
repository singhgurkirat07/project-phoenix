"""
Phoenix AI — Error Handling
Custom exceptions and FastAPI exception handlers.
"""
from fastapi import Request
from fastapi.responses import JSONResponse


class PhoenixError(Exception):
    """Base exception for Phoenix."""
    def __init__(self, message: str, code: str = "PHOENIX_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


class OllamaConnectionError(PhoenixError):
    """Raised when Ollama is unreachable."""
    def __init__(self, url: str):
        super().__init__(
            f"Cannot reach Ollama at {url}. Is it running? Try: ollama serve",
            code="OLLAMA_UNREACHABLE",
        )


class ModelNotFoundError(PhoenixError):
    """Raised when a requested model is not available."""
    def __init__(self, model: str):
        super().__init__(
            f"Model '{model}' not found. Pull it with: ollama pull {model}",
            code="MODEL_NOT_FOUND",
        )


class AgentNotFoundError(PhoenixError):
    """Raised when an unknown agent ID is requested."""
    def __init__(self, agent_id: str):
        super().__init__(
            f"Agent '{agent_id}' does not exist.",
            code="AGENT_NOT_FOUND",
        )


class KnowledgeDocNotFoundError(PhoenixError):
    """Raised when a knowledge document doesn't exist."""
    def __init__(self, doc_id: str):
        super().__init__(
            f"Knowledge document '{doc_id}' not found.",
            code="DOC_NOT_FOUND",
        )


# ── FastAPI Exception Handlers ───────────────────────────────────────

async def phoenix_error_handler(request: Request, exc: PhoenixError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"error": exc.code, "message": exc.message},
    )


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_ERROR",
            "message": "Something went wrong. Check the Phoenix logs.",
        },
    )
