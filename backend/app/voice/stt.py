"""
Phoenix AI — Speech-to-Text (STT)
Uses faster-whisper (CTranslate2-optimized) as primary engine with
standard openai-whisper as fallback. Both run fully locally.

Supports: WAV, MP3, OGG, WebM, M4A audio input.
"""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import NamedTuple

from app.config import get_settings
from app.utils import logger

settings = get_settings()

# Singleton model — loaded lazily, kept in memory
_whisper_model = None
_model_lock = asyncio.Lock()


class TranscriptResult(NamedTuple):
    text: str
    language: str
    duration_s: float
    backend: str


async def transcribe(audio_bytes: bytes, mime_type: str = "audio/webm") -> TranscriptResult:
    """
    Transcribe audio bytes to text.
    Tries faster-whisper first, falls back to openai-whisper.
    Returns TranscriptResult with text, detected language, and duration.
    """
    # Write to temp file
    ext = _mime_to_ext(mime_type)
    Path(settings.audio_temp_path).mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False, dir=settings.audio_temp_path) as f:
        f.write(audio_bytes)
        tmp_path = f.name

    try:
        backend = settings.voice_stt_backend
        if backend == "faster-whisper":
            return await _transcribe_faster_whisper(tmp_path)
        elif backend == "whisper":
            return await _transcribe_openai_whisper(tmp_path)
        else:
            raise RuntimeError(f"Unknown STT backend: {backend}")
    except Exception as e:
        logger.warning(f"STT failed with {settings.voice_stt_backend}, trying fallback: {e}")
        # Try the other backend as fallback
        try:
            if settings.voice_stt_backend == "faster-whisper":
                return await _transcribe_openai_whisper(tmp_path)
            else:
                return await _transcribe_faster_whisper(tmp_path)
        except Exception as e2:
            raise RuntimeError(f"All STT backends failed: {e2}") from e2
    finally:
        Path(tmp_path).unlink(missing_ok=True)


async def _transcribe_faster_whisper(audio_path: str) -> TranscriptResult:
    """Transcribe using faster-whisper (CTranslate2 — faster, lower memory)."""
    global _whisper_model

    async with _model_lock:
        if _whisper_model is None or getattr(_whisper_model, '_backend', '') != 'faster':
            loop = asyncio.get_event_loop()
            _whisper_model = await loop.run_in_executor(None, _load_faster_whisper_model)
            _whisper_model._backend = 'faster'

    model = _whisper_model
    loop = asyncio.get_event_loop()

    def _run():
        segments, info = model.transcribe(
            audio_path,
            beam_size=5,
            vad_filter=True,           # silence removal
            vad_parameters={"min_silence_duration_ms": 500},
        )
        text = " ".join(seg.text for seg in segments).strip()
        return text, info.language, info.duration

    text, language, duration = await loop.run_in_executor(None, _run)
    logger.info(f"STT [faster-whisper]: {len(text)} chars, lang={language}, {duration:.1f}s")
    return TranscriptResult(text=text, language=language, duration_s=duration, backend="faster-whisper")


async def _transcribe_openai_whisper(audio_path: str) -> TranscriptResult:
    """Transcribe using openai-whisper (PyTorch — more compatible)."""
    import whisper
    import time

    loop = asyncio.get_event_loop()

    def _run():
        model = whisper.load_model(settings.whisper_model_size)
        start = time.perf_counter()
        result = model.transcribe(audio_path)
        duration = time.perf_counter() - start
        return result["text"].strip(), result.get("language", "en"), duration

    text, language, duration = await loop.run_in_executor(None, _run)
    logger.info(f"STT [openai-whisper]: {len(text)} chars, lang={language}")
    return TranscriptResult(text=text, language=language, duration_s=duration, backend="openai-whisper")


def _load_faster_whisper_model():
    from faster_whisper import WhisperModel
    logger.info(f"Loading faster-whisper model: {settings.whisper_model_size}")
    model = WhisperModel(
        settings.whisper_model_size,
        device="cpu",
        compute_type="int8",     # quantized — fastest on CPU
    )
    logger.info("faster-whisper model loaded ✓")
    return model


def _mime_to_ext(mime: str) -> str:
    mapping = {
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/wav": ".wav",
        "audio/mp4": ".mp4",
        "audio/mpeg": ".mp3",
        "audio/m4a": ".m4a",
        "audio/x-m4a": ".m4a",
    }
    return mapping.get(mime, ".webm")


async def get_stt_status() -> dict:
    """Return current STT backend status for the settings page."""
    status = {
        "backend": settings.voice_stt_backend,
        "model_size": settings.whisper_model_size,
        "model_loaded": _whisper_model is not None,
        "available": False,
        "error": None,
    }
    try:
        if settings.voice_stt_backend == "faster-whisper":
            import faster_whisper  # noqa
            status["available"] = True
        elif settings.voice_stt_backend == "whisper":
            import whisper  # noqa
            status["available"] = True
    except ImportError as e:
        status["error"] = str(e)
    return status
