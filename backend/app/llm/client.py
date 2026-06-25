"""
Phoenix AI — Ollama LLM Client
Handles all communication with the local Ollama server.
Supports both blocking and streaming completions.
"""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from app.config import get_settings
from app.utils import OllamaConnectionError, ModelNotFoundError, logger

settings = get_settings()


class OllamaClient:
    """Async HTTP client for the Ollama API."""

    def __init__(self, base_url: str | None = None):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self._client = httpx.AsyncClient(timeout=120.0)

    # ── Health & Discovery ────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Return True if Ollama is reachable."""
        try:
            resp = await self._client.get(f"{self.base_url}/api/tags")
            return resp.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> list[dict[str, Any]]:
        """Return list of locally available models."""
        try:
            resp = await self._client.get(f"{self.base_url}/api/tags")
            resp.raise_for_status()
            return resp.json().get("models", [])
        except httpx.ConnectError:
            raise OllamaConnectionError(self.base_url)

    async def pull_model(self, model: str) -> AsyncGenerator[str, None]:
        """Stream model pull progress."""
        async with self._client.stream(
            "POST",
            f"{self.base_url}/api/pull",
            json={"name": model},
        ) as response:
            async for line in response.aiter_lines():
                if line:
                    yield line

    # ── Chat Completion ───────────────────────────────────────────────

    async def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        stream: bool = False,
        options: dict[str, Any] | None = None,
    ) -> str | AsyncGenerator[str, None]:
        """
        Send a chat completion request.
        If stream=True, returns an async generator of token strings.
        If stream=False, returns the full response string.
        """
        if not await self.health_check():
            raise OllamaConnectionError(self.base_url)

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "options": options or {},
        }

        if stream:
            return self._stream_chat(payload)
        else:
            return await self._blocking_chat(payload, model)

    async def _blocking_chat(self, payload: dict, model: str) -> str:
        """Non-streaming chat — returns complete response."""
        try:
            resp = await self._client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            if resp.status_code == 404:
                raise ModelNotFoundError(model)
            resp.raise_for_status()
            data = resp.json()
            return data["message"]["content"]
        except httpx.ConnectError:
            raise OllamaConnectionError(self.base_url)

    async def _stream_chat(self, payload: dict) -> AsyncGenerator[str, None]:
        """Streaming chat — yields tokens as they arrive."""
        try:
            async with self._client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json=payload,
            ) as response:
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        token = chunk.get("message", {}).get("content", "")
                        if token:
                            yield token
                        if chunk.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue
        except httpx.ConnectError:
            raise OllamaConnectionError(self.base_url)

    # ── Embeddings ────────────────────────────────────────────────────

    async def embed(self, text: str, model: str | None = None) -> list[float]:
        """Generate embeddings for a text string."""
        embed_model = model or settings.ollama_embed_model
        try:
            resp = await self._client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": embed_model, "prompt": text},
            )
            resp.raise_for_status()
            return resp.json()["embedding"]
        except httpx.ConnectError:
            raise OllamaConnectionError(self.base_url)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self._client.aclose()


# ── Singleton ─────────────────────────────────────────────────────────

_ollama_client: OllamaClient | None = None


def get_ollama_client() -> OllamaClient:
    """FastAPI dependency: return the shared Ollama client."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
