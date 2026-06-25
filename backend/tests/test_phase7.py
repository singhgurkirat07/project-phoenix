"""
Phoenix AI — Phase 7 Tests
Browser automation, email integration, calendar integration.
"""
import asyncio
from datetime import datetime, timezone, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base
from app.database import get_db
from app.main import app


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


# ── TTS Markdown stripping (already tested but verify import) ─────────

class TestMarkdownStripping:
    def test_code_blocks_replaced(self):
        from app.voice.tts import _strip_markdown
        result = _strip_markdown("Here: ```python\nx=1\n```")
        assert "[code block]" in result
        assert "```" not in result

    def test_plain_text_preserved(self):
        from app.voice.tts import _strip_markdown
        assert "hello world" in _strip_markdown("hello world")


# ── Browser integration tests ─────────────────────────────────────────

class TestBrowserEngine:
    def test_browser_module_importable(self):
        from app.integrations.browser import BrowserSession, get_session, close_session
        assert BrowserSession is not None

    def test_page_state_dataclass(self):
        from app.integrations.browser import PageState
        state = PageState(
            url="https://example.com", title="Example",
            text_content="Hello world", screenshot_b64="",
            links=[], forms=[],
        )
        assert state.url == "https://example.com"
        assert state.title == "Example"
        assert state.error is None

    def test_browser_action_dataclass(self):
        from app.integrations.browser import BrowserAction
        action = BrowserAction(
            action="navigate", params={"url": "https://example.com"},
            success=True, result="Navigated to example.com",
        )
        assert action.success is True
        assert action.page_state is None


class TestBrowserAPI:
    @pytest.mark.asyncio
    async def test_browser_status_no_session(self, client):
        r = await client.get("/api/v1/browser/status")
        assert r.status_code == 200
        data = r.json()
        # Either returns page state or error — both valid
        assert "session_id" in data

    @pytest.mark.asyncio
    async def test_browser_close_session(self, client):
        r = await client.delete("/api/v1/browser/session")
        assert r.status_code == 200
        assert "closed" in r.json()


# ── Email integration tests ───────────────────────────────────────────

class TestEmailClient:
    def test_email_config_gmail_defaults(self):
        from app.integrations.email_client import EmailConfig
        config = EmailConfig(
            email_address="test@gmail.com",
            password="app_password",
            provider="gmail",
        )
        assert config.imap_host == "imap.gmail.com"
        assert config.smtp_host == "smtp.gmail.com"
        assert config.imap_port == 993
        assert config.smtp_port == 587

    def test_email_config_outlook_defaults(self):
        from app.integrations.email_client import EmailConfig
        config = EmailConfig(
            email_address="test@outlook.com",
            password="pass",
            provider="outlook",
        )
        assert config.imap_host == "imap-mail.outlook.com"
        assert config.smtp_host == "smtp-mail.outlook.com"

    def test_email_config_custom(self):
        from app.integrations.email_client import EmailConfig
        config = EmailConfig(
            email_address="test@company.com",
            password="pass",
            provider="custom",
            imap_host="mail.company.com",
            smtp_host="smtp.company.com",
        )
        assert config.imap_host == "mail.company.com"

    def test_email_message_dataclass(self):
        from app.integrations.email_client import EmailMessage
        msg = EmailMessage(
            id="1", subject="Test", sender="from@example.com",
            recipients=["to@example.com"], date="Mon, 1 Jan 2025",
            body="Hello", is_read=False, has_attachments=False,
        )
        assert msg.subject == "Test"
        assert msg.is_read is False


class TestEmailAPI:
    @pytest.mark.asyncio
    async def test_email_status_not_connected(self, client):
        r = await client.get("/api/v1/email/status")
        assert r.status_code == 200
        data = r.json()
        assert data["connected"] is False
        assert data["email"] is None

    @pytest.mark.asyncio
    async def test_email_inbox_not_connected(self, client):
        r = await client.get("/api/v1/email/inbox")
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_email_send_not_connected(self, client):
        r = await client.post("/api/v1/email/send", json={
            "to": "test@example.com", "subject": "Test", "body": "Hello"
        })
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_email_summarize_not_connected(self, client):
        r = await client.post("/api/v1/email/summarize", json={"limit": 5})
        assert r.status_code == 400


# ── Calendar integration tests ────────────────────────────────────────

class TestCalendarClient:
    def test_calendar_event_dataclass(self):
        from app.integrations.calendar_client import CalendarEvent
        now = datetime.now(timezone.utc)
        ev = CalendarEvent(
            id="ev1", title="Team Meeting",
            start=now, end=now + timedelta(hours=1),
        )
        assert ev.title == "Team Meeting"
        assert ev.duration_minutes == 60
        assert ev.is_upcoming is True

    def test_calendar_event_past(self):
        from app.integrations.calendar_client import CalendarEvent
        past = datetime.now(timezone.utc) - timedelta(days=1)
        ev = CalendarEvent(id="ev2", title="Past Event", start=past, end=past + timedelta(hours=1))
        assert ev.is_upcoming is False

    def test_calendar_event_to_dict(self):
        from app.integrations.calendar_client import CalendarEvent
        now = datetime.now(timezone.utc)
        ev = CalendarEvent(id="ev3", title="Sprint Review", start=now, end=now + timedelta(hours=2))
        d = ev.to_dict()
        assert d["title"] == "Sprint Review"
        assert d["duration_minutes"] == 120
        assert "start" in d
        assert "end" in d

    def test_find_free_slots_no_events(self):
        from app.integrations.calendar_client import CalendarClient
        client = CalendarClient()
        slots = client.find_free_slots(events=[], duration_minutes=60, days_ahead=3)
        assert len(slots) > 0
        # Each slot should be 60 minutes
        for start, end in slots:
            diff = (end - start).total_seconds() / 60
            assert diff == 60

    def test_find_free_slots_with_conflict(self):
        from app.integrations.calendar_client import CalendarClient, CalendarEvent
        now = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
        # Block 10-11am today
        blocking_event = CalendarEvent(
            id="block", title="Blocked", start=now, end=now + timedelta(hours=1)
        )
        client = CalendarClient()
        slots = client.find_free_slots([blocking_event], duration_minutes=60, days_ahead=1)
        # 10am slot should not appear
        for start, end in slots:
            assert not (start.hour == 10 and start.date() == now.date())

    def test_caldav_config(self):
        from app.integrations.calendar_client import CalDAVConfig
        config = CalDAVConfig(
            url="https://caldav.icloud.com",
            username="user@icloud.com",
            password="app_password",
        )
        assert config.url == "https://caldav.icloud.com"
        assert config.calendar_name == ""


class TestCalendarAPI:
    @pytest.mark.asyncio
    async def test_calendar_status_not_connected(self, client):
        r = await client.get("/api/v1/calendar/status")
        assert r.status_code == 200
        data = r.json()
        assert data["connected"] is False

    @pytest.mark.asyncio
    async def test_calendar_events_not_connected(self, client):
        r = await client.get("/api/v1/calendar/events")
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_calendar_free_slots_not_connected(self, client):
        r = await client.get("/api/v1/calendar/free-slots")
        assert r.status_code == 400

    @pytest.mark.asyncio
    async def test_calendar_today_not_connected(self, client):
        r = await client.get("/api/v1/calendar/today")
        assert r.status_code == 400


# ── Browser agent registration ────────────────────────────────────────

class TestBrowserAgent:
    @pytest.mark.asyncio
    async def test_browser_agent_registered(self):
        from app.llm.client import get_ollama_client
        from app.agents.orchestrator import AgentOrchestrator
        from unittest.mock import MagicMock
        mock_client = MagicMock()
        orch = AgentOrchestrator(mock_client)
        agents = {a.id for a in orch.list_agents()}
        assert "browser" in agents

    @pytest.mark.asyncio
    async def test_browser_agent_capabilities(self):
        from app.agents.browser_agent import BrowserAgent
        from unittest.mock import MagicMock
        agent = BrowserAgent(MagicMock())
        assert agent.id == "browser"
        assert "Web navigation" in agent.capabilities
        assert len(agent.capabilities) >= 5

    @pytest.mark.asyncio
    async def test_browser_agent_can_handle_web_tasks(self):
        from app.agents.browser_agent import BrowserAgent
        from unittest.mock import MagicMock
        agent = BrowserAgent(MagicMock())
        assert agent.can_handle("browse to github.com") > 0.5
        assert agent.can_handle("navigate to this website") > 0.5
        assert agent.can_handle("write a poem") < 0.5

    @pytest.mark.asyncio
    async def test_agents_endpoint_includes_browser(self, client):
        r = await client.get("/api/v1/agents")
        assert r.status_code == 200
        agents = r.json()["agents"]
        ids = [a["id"] for a in agents]
        assert "browser" in ids
