"""
Phoenix AI — Application Configuration (Phase 6: Voice added)
"""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────
    app_name: str = "Phoenix"
    app_env: str = "development"
    app_port: int = 8000
    debug: bool = True

    # ── Ollama ───────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "qwen3:8b"
    ollama_embed_model: str = "nomic-embed-text"

    # ── Database ─────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./data/phoenix.db"
    chroma_path: str = "./data/chroma"

    # ── Storage ──────────────────────────────────
    uploads_path: str = "./data/uploads"
    workspace_path: str = "./data/workspace"

    # ── Web Search ───────────────────────────────
    brave_api_key: str = ""

    # ── Security ─────────────────────────────────
    secret_key: str = "dev-secret-key-change-in-production"
    cors_origins: str = "http://localhost:5173,http://localhost:3000,app://."

    # ── Voice (Phase 6) ──────────────────────────
    # STT: "faster-whisper" | "whisper" | "none"
    voice_stt_backend: str = "faster-whisper"
    # Whisper model: tiny(39MB) | base(74MB) | small(244MB) | medium(769MB)
    whisper_model_size: str = "base"
    # TTS: "piper" | "system" | "none"
    voice_tts_backend: str = "piper"
    # Piper voice model name (downloaded on first use)
    piper_voice: str = "en_US-lessac-medium"
    # Audio working directory
    audio_temp_path: str = "./data/audio"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def data_dir(self) -> Path:
        return Path("./data")

    def ensure_dirs(self) -> None:
        for path in [
            self.data_dir,
            Path(self.uploads_path),
            Path(self.workspace_path),
            Path(self.chroma_path),
            Path(self.audio_temp_path),
        ]:
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
