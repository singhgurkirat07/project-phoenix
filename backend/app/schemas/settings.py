"""
Phoenix AI — Settings Schemas
"""
from pydantic import BaseModel


class ModelInfo(BaseModel):
    name: str
    size: int | None = None
    modified_at: str | None = None


class SettingsOut(BaseModel):
    default_model: str
    embed_model: str
    ollama_url: str
    theme: str = "dark"
    user_name: str | None = None
    available_models: list[ModelInfo] = []


class SettingsUpdate(BaseModel):
    default_model: str | None = None
    theme: str | None = None
    user_name: str | None = None
