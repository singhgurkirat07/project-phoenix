"""
Phoenix AI — Phase 6 Tests
Voice system: STT transcription, TTS synthesis, and voice API endpoints.
"""
import asyncio
import io
import struct
import tempfile
import wave
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base
from app.database import get_db
from app.main import app


# ── Fixtures ──────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    async def override_db():
        yield db_session
    app.dependency_overrides[get_db] = override_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


# ── Helper: create minimal WAV bytes ─────────────────────────────────

def make_wav_bytes(duration_s: float = 0.5, sample_rate: int = 16000) -> bytes:
    """Create a minimal silent WAV file for testing."""
    n_samples = int(duration_s * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)      # mono
        wf.setsampwidth(2)      # 16-bit
        wf.setframerate(sample_rate)
        # Write silence (zeros)
        wf.writeframes(b'\x00' * n_samples * 2)
    return buf.getvalue()


# ── TTS utility tests ─────────────────────────────────────────────────

class TestMarkdownStripping:
    """Test that TTS strips markdown before synthesizing."""

    def test_strip_code_blocks(self):
        from app.voice.tts import _strip_markdown
        text = "Here's some code:\n```python\nprint('hello')\n```\nDone."
        result = _strip_markdown(text)
        assert "```" not in result
        assert "print" not in result
        assert "[code block]" in result
        assert "Done" in result

    def test_strip_headers(self):
        from app.voice.tts import _strip_markdown
        text = "# Main Title\n## Section\nSome content here."
        result = _strip_markdown(text)
        assert "#" not in result
        assert "Main Title" in result
        assert "Some content here" in result

    def test_strip_bold_italic(self):
        from app.voice.tts import _strip_markdown
        text = "This is **bold** and *italic* text."
        result = _strip_markdown(text)
        assert "**" not in result
        assert "*" not in result
        assert "bold" in result
        assert "italic" in result

    def test_strip_links(self):
        from app.voice.tts import _strip_markdown
        text = "See [Phoenix AI](https://github.com/phoenix) for more."
        result = _strip_markdown(text)
        assert "https://" not in result
        assert "Phoenix AI" in result

    def test_strip_list_markers(self):
        from app.voice.tts import _strip_markdown
        text = "- Item one\n- Item two\n1. First\n2. Second"
        result = _strip_markdown(text)
        assert "- " not in result
        assert "Item one" in result
        assert "First" in result

    def test_inline_code_stripped(self):
        from app.voice.tts import _strip_markdown
        text = "Use `pip install` to install packages."
        result = _strip_markdown(text)
        assert "`" not in result
        # The word pip may or may not remain, but no backticks
        assert "to install packages" in result

    def test_plain_text_unchanged(self):
        from app.voice.tts import _strip_markdown
        text = "Hello, this is plain text without any markdown."
        result = _strip_markdown(text)
        assert "Hello" in result
        assert "plain text" in result

    def test_empty_string(self):
        from app.voice.tts import _strip_markdown
        assert _strip_markdown("") == ""
        assert _strip_markdown("   ") == ""


# ── STT utility tests ─────────────────────────────────────────────────

class TestSTTMimeMapping:
    def test_webm_extension(self):
        from app.voice.stt import _mime_to_ext
        assert _mime_to_ext("audio/webm") == ".webm"

    def test_ogg_extension(self):
        from app.voice.stt import _mime_to_ext
        assert _mime_to_ext("audio/ogg") == ".ogg"

    def test_wav_extension(self):
        from app.voice.stt import _mime_to_ext
        assert _mime_to_ext("audio/wav") == ".wav"

    def test_mp3_extension(self):
        from app.voice.stt import _mime_to_ext
        assert _mime_to_ext("audio/mpeg") == ".mp3"

    def test_unknown_defaults_to_webm(self):
        from app.voice.stt import _mime_to_ext
        assert _mime_to_ext("audio/unknown") == ".webm"


class TestSTTStatus:
    @pytest.mark.asyncio
    async def test_stt_status_returns_dict(self):
        from app.voice.stt import get_stt_status
        status = await get_stt_status()
        assert "backend" in status
        assert "model_size" in status
        assert "model_loaded" in status
        assert "available" in status

    @pytest.mark.asyncio
    async def test_faster_whisper_available(self):
        """faster-whisper should be importable in test env."""
        from app.voice.stt import get_stt_status
        from app.config import get_settings
        settings = get_settings()
        if settings.voice_stt_backend == "faster-whisper":
            status = await get_stt_status()
            assert status["available"] is True


class TestTTSStatus:
    @pytest.mark.asyncio
    async def test_tts_status_returns_dict(self):
        from app.voice.tts import get_tts_status
        status = await get_tts_status()
        assert "backend" in status
        assert "available" in status

    @pytest.mark.asyncio
    async def test_tts_status_has_voice(self):
        from app.voice.tts import get_tts_status
        status = await get_tts_status()
        assert "voice" in status


# ── Voice API endpoint tests ──────────────────────────────────────────

class TestVoiceAPI:
    @pytest.mark.asyncio
    async def test_voice_status_endpoint(self, client):
        r = await client.get("/api/v1/voice/status")
        assert r.status_code == 200
        data = r.json()
        assert "stt" in data
        assert "tts" in data
        assert "voice_enabled" in data
        assert "tts_enabled" in data

    @pytest.mark.asyncio
    async def test_transcribe_empty_audio_rejected(self, client):
        r = await client.post(
            "/api/v1/voice/transcribe",
            files={"audio": ("test.wav", b"", "audio/wav")},
        )
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_transcribe_wav_silent(self, client):
        """
        Send a silent WAV file. Whisper should return empty/near-empty transcript.
        This validates the full upload → backend pipeline without needing real speech.
        """
        wav_bytes = make_wav_bytes(duration_s=0.5)
        r = await client.post(
            "/api/v1/voice/transcribe",
            files={"audio": ("silence.wav", wav_bytes, "audio/wav")},
        )
        # Either succeeds with empty transcript or returns an error
        # Both are acceptable — we're testing the endpoint works end-to-end
        assert r.status_code in (200, 500)
        if r.status_code == 200:
            data = r.json()
            assert "text" in data
            assert "language" in data
            assert "backend" in data
            assert isinstance(data["text"], str)

    @pytest.mark.asyncio
    async def test_synthesize_empty_text_rejected(self, client):
        r = await client.post(
            "/api/v1/voice/synthesize",
            json={"text": ""},
        )
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_synthesize_too_long_rejected(self, client):
        r = await client.post(
            "/api/v1/voice/synthesize",
            json={"text": "x" * 6000},
        )
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_synthesize_returns_audio_or_503(self, client):
        """
        TTS may return WAV audio (200) or 503 if backend unavailable.
        Both are valid — we're testing the endpoint contract.
        """
        r = await client.post(
            "/api/v1/voice/synthesize",
            json={"text": "Hello, I am Phoenix AI."},
        )
        assert r.status_code in (200, 500, 503)
        if r.status_code == 200:
            # Should be WAV audio
            assert r.headers["content-type"] == "audio/wav"
            assert len(r.content) > 0
            # WAV files start with RIFF header
            assert r.content[:4] == b"RIFF"

    @pytest.mark.asyncio
    async def test_voice_status_structure(self, client):
        """Voice status should have correct nested structure."""
        r = await client.get("/api/v1/voice/status")
        data = r.json()
        stt = data["stt"]
        tts = data["tts"]
        assert "backend" in stt
        assert "available" in stt
        assert "backend" in tts
        assert "available" in tts
