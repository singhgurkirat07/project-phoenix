"""
Phoenix AI — Embedder
Generates text embeddings using Ollama (nomic-embed-text) with a
lightweight sentence-transformers fallback when Ollama is offline.
"""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from app.config import get_settings
from app.utils import logger

if TYPE_CHECKING:
    pass

settings = get_settings()

# Singleton fallback model (loaded lazily)
_st_model = None
_st_lock = asyncio.Lock()


async def get_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Embed a batch of texts.
    Tries Ollama first; falls back to sentence-transformers if unavailable.
    Returns list of embedding vectors (one per text).
    """
    if not texts:
        return []

    # Try Ollama
    try:
        from app.llm.client import get_ollama_client
        client = get_ollama_client()
        if await client.health_check():
            embeddings = []
            # Ollama doesn't batch — embed sequentially
            for text in texts:
                emb = await client.embed(text, model=settings.ollama_embed_model)
                embeddings.append(emb)
            logger.debug(f"Embedded {len(texts)} chunks via Ollama ({settings.ollama_embed_model})")
            return embeddings
    except Exception as e:
        logger.warning(f"Ollama embedding failed, trying fallback: {e}")

    # Fallback: sentence-transformers (tiny all-MiniLM-L6-v2)
    return await _embed_sentence_transformers(texts)


async def get_single_embedding(text: str) -> list[float] | None:
    """Embed a single string. Returns None on total failure."""
    try:
        results = await get_embeddings([text])
        return results[0] if results else None
    except Exception:
        return None


async def _embed_sentence_transformers(texts: list[str]) -> list[list[float]]:
    """Fallback: use sentence-transformers all-MiniLM-L6-v2 (384-dim)."""
    global _st_model
    try:
        async with _st_lock:
            if _st_model is None:
                # Load in executor to avoid blocking event loop
                loop = asyncio.get_event_loop()
                _st_model = await loop.run_in_executor(
                    None, _load_st_model
                )

        if _st_model is None:
            raise RuntimeError("sentence-transformers model failed to load")

        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None, lambda: _st_model.encode(texts, show_progress_bar=False).tolist()
        )
        logger.debug(f"Embedded {len(texts)} chunks via sentence-transformers (fallback)")
        return embeddings
    except Exception as e:
        logger.error(f"All embedding methods failed: {e}")
        # Return zero vectors as last resort (allows pipeline to continue)
        return [[0.0] * 384 for _ in texts]


def _load_st_model():
    """Synchronously load the sentence-transformers model."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        logger.info("Loaded sentence-transformers fallback model (all-MiniLM-L6-v2)")
        return model
    except Exception as e:
        logger.warning(f"sentence-transformers not available: {e}")
        return None


async def get_embedding_dimension() -> int:
    """Return the embedding dimension for the current model."""
    try:
        emb = await get_single_embedding("test")
        return len(emb) if emb else 384
    except Exception:
        return 384
