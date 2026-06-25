"""
Phoenix AI — Settings API Routes
GET /api/v1/settings         — get current settings
PUT /api/v1/settings         — update settings
GET /api/v1/settings/models  — available Ollama models
POST /api/v1/settings/models/pull — pull a new model
"""
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.llm.client import get_ollama_client
from app.schemas.settings import ModelInfo, SettingsOut, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])
_settings = get_settings()

# In-memory settings store (Phase 2: move to SQLite)
_runtime_settings: dict = {
    "default_model": _settings.ollama_default_model,
    "embed_model": _settings.ollama_embed_model,
    "theme": "dark",
    "user_name": None,
}


@router.get("", response_model=SettingsOut)
async def get_current_settings():
    ollama = get_ollama_client()
    available = []
    try:
        models = await ollama.list_models()
        available = [
            ModelInfo(
                name=m.get("name", ""),
                size=m.get("size"),
                modified_at=str(m.get("modified_at", "")),
            )
            for m in models
        ]
    except Exception:
        pass

    return SettingsOut(
        default_model=_runtime_settings["default_model"],
        embed_model=_runtime_settings["embed_model"],
        ollama_url=_settings.ollama_base_url,
        theme=_runtime_settings["theme"],
        user_name=_runtime_settings["user_name"],
        available_models=available,
    )


@router.put("", response_model=SettingsOut)
async def update_settings(updates: SettingsUpdate):
    if updates.default_model:
        _runtime_settings["default_model"] = updates.default_model
    if updates.theme:
        _runtime_settings["theme"] = updates.theme
    if updates.user_name is not None:
        _runtime_settings["user_name"] = updates.user_name
    return await get_current_settings()


@router.get("/models", response_model=list[ModelInfo])
async def list_models():
    """List all locally available Ollama models."""
    ollama = get_ollama_client()
    models = await ollama.list_models()
    return [
        ModelInfo(
            name=m.get("name", ""),
            size=m.get("size"),
            modified_at=str(m.get("modified_at", "")),
        )
        for m in models
    ]


@router.get("/health")
async def health_check():
    """Check system health: Ollama connection, available models."""
    ollama = get_ollama_client()
    ollama_ok = await ollama.health_check()
    models = []
    if ollama_ok:
        try:
            models = [m.get("name") for m in await ollama.list_models()]
        except Exception:
            pass

    return {
        "status": "ok" if ollama_ok else "degraded",
        "ollama": {
            "connected": ollama_ok,
            "url": _settings.ollama_base_url,
            "models": models,
        },
        "version": "1.0.0",
        "app": _settings.app_name,
    }
