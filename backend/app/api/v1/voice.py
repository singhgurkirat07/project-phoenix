"""
Phoenix AI — Voice API  (Phase 6)
POST /api/v1/voice/transcribe   — upload audio, returns transcript text
POST /api/v1/voice/synthesize   — send text, stream back WAV audio
GET  /api/v1/voice/status       — STT + TTS backend status
"""
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from app.config import get_settings
from app.utils import logger
from app.voice import transcribe, synthesize, get_stt_status, get_tts_status

settings = get_settings()
router = APIRouter(prefix="/voice", tags=["voice"])

MAX_AUDIO_SIZE = 25 * 1024 * 1024  # 25 MB


# ── Schemas ───────────────────────────────────────────────────────────

class TranscribeResponse(BaseModel):
    text: str
    language: str
    duration_s: float
    backend: str


class SynthesizeRequest(BaseModel):
    text: str
    voice: str | None = None   # override default voice


# ── Routes ────────────────────────────────────────────────────────────

@router.get("/status")
async def voice_status():
    """Return availability status of STT and TTS backends."""
    stt = await get_stt_status()
    tts = await get_tts_status()
    return {
        "stt": stt,
        "tts": tts,
        "voice_enabled": stt["available"],
        "tts_enabled": tts["available"],
    }


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    audio: UploadFile = File(...),
    language: str = Form(default=""),  # hint, empty = auto-detect
):
    """
    Transcribe uploaded audio to text using Whisper.
    Accepts: audio/webm, audio/wav, audio/ogg, audio/mp4, audio/mpeg
    """
    content_type = audio.content_type or "audio/webm"
    audio_bytes = await audio.read()

    if len(audio_bytes) == 0:
        raise HTTPException(400, "Empty audio file")
    if len(audio_bytes) > MAX_AUDIO_SIZE:
        raise HTTPException(413, f"Audio too large (max {MAX_AUDIO_SIZE // 1024 // 1024}MB)")

    logger.info(f"STT request: {len(audio_bytes)} bytes, type={content_type}")

    try:
        result = await transcribe(audio_bytes, mime_type=content_type)
        return TranscribeResponse(
            text=result.text,
            language=result.language,
            duration_s=result.duration_s,
            backend=result.backend,
        )
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(500, f"Transcription failed: {e}")


@router.post("/synthesize")
async def synthesize_speech(body: SynthesizeRequest):
    """
    Convert text to speech.
    Returns WAV audio as binary response.
    Frontend plays it with the Web Audio API or <audio> element.
    """
    if not body.text.strip():
        raise HTTPException(400, "Empty text")
    if len(body.text) > 5000:
        raise HTTPException(400, "Text too long (max 5000 chars)")

    logger.info(f"TTS request: {len(body.text)} chars")

    try:
        result = await synthesize(body.text)
        return Response(
            content=result.audio_bytes,
            media_type="audio/wav",
            headers={
                "X-TTS-Backend": result.backend,
                "X-Sample-Rate": str(result.sample_rate),
            },
        )
    except RuntimeError as e:
        # TTS disabled or unavailable — return 503
        raise HTTPException(503, str(e))
    except Exception as e:
        logger.error(f"TTS failed: {e}")
        raise HTTPException(500, f"TTS failed: {e}")


@router.post("/synthesize/stream")
async def synthesize_speech_stream(body: SynthesizeRequest):
    """
    Stream TTS audio as it's generated (sentence by sentence).
    Better UX for long responses — audio starts playing sooner.
    """
    if not body.text.strip():
        raise HTTPException(400, "Empty text")

    import re

    async def generate():
        # Split into sentences for streaming
        sentences = re.split(r'(?<=[.!?])\s+', body.text.strip())
        for sentence in sentences:
            if not sentence.strip():
                continue
            try:
                result = await synthesize(sentence)
                yield result.audio_bytes
            except Exception as e:
                logger.warning(f"TTS stream chunk failed: {e}")
                continue

    return StreamingResponse(generate(), media_type="audio/wav")
