"""
Phoenix AI — Text-to-Speech (TTS)
Uses Piper TTS (fast, local neural TTS) as primary engine.
Falls back to system TTS (macOS say / Linux espeak) when Piper unavailable.

Output: WAV audio bytes, ready to stream to the browser.
"""
from __future__ import annotations

import asyncio
import re
import subprocess
import tempfile
from pathlib import Path

from app.config import get_settings
from app.utils import logger

settings = get_settings()

# Piper voice model cache dir
PIPER_MODELS_DIR = Path("./data/piper_models")


class TTSResult:
    def __init__(self, audio_bytes: bytes, format: str, sample_rate: int, backend: str):
        self.audio_bytes = audio_bytes
        self.format = format               # "wav"
        self.sample_rate = sample_rate     # 22050 or 16000
        self.backend = backend


async def synthesize(text: str) -> TTSResult:
    """
    Convert text to speech audio bytes.
    Strips markdown formatting before synthesis.
    """
    clean = _strip_markdown(text)
    # Cap length to avoid very long TTS responses
    if len(clean) > 1000:
        clean = clean[:997] + "..."

    backend = settings.voice_tts_backend
    if backend == "piper":
        try:
            return await _synthesize_piper(clean)
        except Exception as e:
            logger.warning(f"Piper TTS failed, trying system fallback: {e}")
            return await _synthesize_system(clean)
    elif backend == "system":
        return await _synthesize_system(clean)
    else:
        raise RuntimeError(f"TTS disabled (backend={backend})")


async def _synthesize_piper(text: str) -> TTSResult:
    """
    Synthesize with Piper TTS.
    Piper must be installed: pip install piper-tts
    Models are downloaded on first use to ./data/piper_models/
    """
    PIPER_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    loop = asyncio.get_event_loop()
    audio_bytes = await loop.run_in_executor(None, _run_piper, text)
    return TTSResult(audio_bytes=audio_bytes, format="wav", sample_rate=22050, backend="piper")


def _run_piper(text: str) -> bytes:
    """Synchronously run Piper TTS (CPU-bound, runs in thread pool)."""
    try:
        from piper.voice import PiperVoice
        import wave
        import io

        model_path = PIPER_MODELS_DIR / f"{settings.piper_voice}.onnx"
        config_path = PIPER_MODELS_DIR / f"{settings.piper_voice}.onnx.json"

        # Download model files if not present
        if not model_path.exists():
            _download_piper_model(settings.piper_voice)

        voice = PiperVoice.load(str(model_path), config_path=str(config_path))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            voice.synthesize(text, wf)
        return buf.getvalue()
    except ImportError:
        raise RuntimeError("piper-tts not installed. Run: pip install piper-tts")


def _download_piper_model(voice_name: str) -> None:
    """Download Piper voice model from HuggingFace Hub."""
    logger.info(f"Downloading Piper voice model: {voice_name}")
    base_url = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
    # voice_name format: en_US-lessac-medium
    lang = voice_name.split("-")[0].replace("_", "/")  # en_US → en/en_US
    lang_prefix = lang.split("/")[0]  # en
    model_url = f"{base_url}/{lang_prefix}/{lang}/{voice_name}/{voice_name}.onnx"
    config_url = f"{model_url}.json"

    import urllib.request
    for url, dest in [
        (model_url, PIPER_MODELS_DIR / f"{voice_name}.onnx"),
        (config_url, PIPER_MODELS_DIR / f"{voice_name}.onnx.json"),
    ]:
        if not dest.exists():
            logger.info(f"  Downloading: {url}")
            urllib.request.urlretrieve(url, str(dest))
    logger.info(f"Piper model downloaded: {voice_name} ✓")


async def _synthesize_system(text: str) -> TTSResult:
    """
    Fallback: use OS-level TTS.
    macOS: afplay / say  |  Linux: espeak / espeak-ng
    """
    import platform
    import io
    import wave

    loop = asyncio.get_event_loop()
    system = platform.system()

    Path(settings.audio_temp_path).mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False, dir=settings.audio_temp_path) as f:
        out_path = f.name

    try:
        if system == "Darwin":
            # macOS — use `say` command
            proc = await asyncio.create_subprocess_exec(
                "say", "-o", out_path, "--data-format=LEF32@22050", text,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            # Convert to WAV with sox or just read raw
            audio_bytes = Path(out_path).read_bytes()
            return TTSResult(audio_bytes=audio_bytes, format="wav", sample_rate=22050, backend="system-say")

        else:
            # Linux — use espeak-ng
            proc = await asyncio.create_subprocess_exec(
                "espeak-ng", "-w", out_path, "-s", "160", text,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            audio_bytes = Path(out_path).read_bytes()
            return TTSResult(audio_bytes=audio_bytes, format="wav", sample_rate=22050, backend="espeak-ng")

    finally:
        Path(out_path).unlink(missing_ok=True)


def _strip_markdown(text: str) -> str:
    """Remove markdown formatting for cleaner TTS output."""
    # Remove code blocks entirely (don't read source code aloud)
    text = re.sub(r'```[\s\S]*?```', '[code block]', text)
    text = re.sub(r'`[^`]+`', '', text)
    # Remove headers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Remove bold/italic
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'_(.+?)_', r'\1', text)
    # Remove links — keep link text
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Remove horizontal rules
    text = re.sub(r'^[-*_]{3,}$', '', text, flags=re.MULTILINE)
    # Remove list markers
    text = re.sub(r'^[\-\*\+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\d+\.\s+', '', text, flags=re.MULTILINE)
    # Collapse whitespace
    text = re.sub(r'\n{2,}', '. ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


async def get_tts_status() -> dict:
    """Return TTS backend status for the settings page."""
    status = {
        "backend": settings.voice_tts_backend,
        "voice": settings.piper_voice,
        "available": False,
        "model_downloaded": False,
        "error": None,
    }
    if settings.voice_tts_backend == "piper":
        model_path = PIPER_MODELS_DIR / f"{settings.piper_voice}.onnx"
        status["model_downloaded"] = model_path.exists()
        try:
            import piper  # noqa
            status["available"] = True
        except ImportError as e:
            status["error"] = f"piper-tts not installed: {e}"
    elif settings.voice_tts_backend == "system":
        status["available"] = True
    return status
