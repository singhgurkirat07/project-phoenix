"""
Phoenix AI — Phase 5 Tests
Search, export, and polish endpoints.
"""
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


# ── Seed helpers ──────────────────────────────────────────────────────

async def seed_data(client):
    """Create a set of content across all types for search testing."""
    # Notes
    await client.post("/api/v1/notes", json={
        "title": "FastAPI Best Practices",
        "content": "Always use async endpoints when doing IO-bound work in FastAPI.",
        "type": "note",
    })
    await client.post("/api/v1/notes", json={
        "title": "RAG Pipeline Notes",
        "content": "ChromaDB stores vector embeddings for semantic similarity search.",
        "type": "note",
    })
    # Tasks
    await client.post("/api/v1/tasks", json={"title": "Implement FastAPI search endpoint", "priority": "high"})
    await client.post("/api/v1/tasks", json={"title": "Add ChromaDB integration", "priority": "medium"})
    # Goals
    await client.post("/api/v1/goals", json={"title": "Master FastAPI and async Python"})
    await client.post("/api/v1/goals", json={"title": "Build production-ready RAG pipeline"})


# ── Global search tests ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_search_requires_query(client):
    r = await client.get("/api/v1/search")
    assert r.status_code == 422  # validation error — q is required


@pytest.mark.asyncio
async def test_search_empty_returns_empty(client):
    r = await client.get("/api/v1/search?q=xyznonexistent12345")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_search_finds_notes(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=FastAPI&types=note")
    assert r.status_code == 200
    results = r.json()
    assert len(results) > 0
    assert all(r["type"] == "note" for r in results)
    assert any("FastAPI" in r["title"] for r in results)


@pytest.mark.asyncio
async def test_search_finds_tasks(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=ChromaDB&types=task")
    assert r.status_code == 200
    results = r.json()
    assert any("ChromaDB" in r["title"] for r in results)


@pytest.mark.asyncio
async def test_search_finds_goals(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=FastAPI&types=goal")
    assert r.status_code == 200
    results = r.json()
    assert any("FastAPI" in r["title"] for r in results)


@pytest.mark.asyncio
async def test_search_all_types(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=FastAPI")
    assert r.status_code == 200
    results = r.json()
    types_found = {r["type"] for r in results}
    # Should find notes, tasks, and goals all mentioning FastAPI
    assert len(types_found) >= 2


@pytest.mark.asyncio
async def test_search_results_have_required_fields(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=RAG")
    assert r.status_code == 200
    for result in r.json():
        assert "type" in result
        assert "id" in result
        assert "title" in result
        assert "snippet" in result
        assert "score" in result
        assert "url" in result
        assert 0.0 <= result["score"] <= 1.0


@pytest.mark.asyncio
async def test_search_results_sorted_by_score(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=FastAPI")
    results = r.json()
    if len(results) >= 2:
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_search_respects_limit(client):
    await seed_data(client)
    r = await client.get("/api/v1/search?q=FastAPI&limit=1")
    assert r.status_code == 200
    assert len(r.json()) <= 1


# ── Conversation export tests ─────────────────────────────────────────

@pytest_asyncio.fixture
async def conv_with_messages(client):
    """Create a conversation via the notes endpoint as a proxy (no Ollama needed)."""
    from app.models import Conversation, Message
    from app.utils import new_id, utcnow

    # Directly insert via the db override
    conv_id = new_id()
    return conv_id


@pytest.mark.asyncio
async def test_export_nonexistent_conversation(client):
    r = await client.get("/api/v1/chat/conversations/nonexistent/export?format=markdown")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_export_format_validation(client):
    r = await client.get("/api/v1/chat/conversations/someid/export?format=invalid_format")
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_export_conversation_markdown(client, db_session):
    """Create a conversation in DB then export it."""
    from app.models import Conversation, Message
    from app.utils import new_id, utcnow

    conv_id = new_id()
    conv = Conversation(
        id=conv_id, title="Test Export Chat",
        agent_id="jarvis", model="qwen3:8b",
    )
    db_session.add(conv)

    for role, content in [("user", "Hello Phoenix!"), ("assistant", "Hello! How can I help you today?")]:
        db_session.add(Message(
            id=new_id(), conversation_id=conv_id,
            role=role, content=content, agent_id="jarvis",
        ))
    await db_session.commit()

    r = await client.get(f"/api/v1/chat/conversations/{conv_id}/export?format=markdown")
    assert r.status_code == 200
    body = r.text
    assert "Test Export Chat" in body
    assert "Hello Phoenix!" in body
    assert "Hello! How can I help" in body
    assert "jarvis" in body


@pytest.mark.asyncio
async def test_export_conversation_json(client, db_session):
    from app.models import Conversation, Message
    from app.utils import new_id

    conv_id = new_id()
    db_session.add(Conversation(id=conv_id, title="JSON Export Test", agent_id="coder", model="qwen3:8b"))
    db_session.add(Message(id=new_id(), conversation_id=conv_id, role="user", content="Write a hello world", agent_id="coder"))
    await db_session.commit()

    r = await client.get(f"/api/v1/chat/conversations/{conv_id}/export?format=json")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == conv_id
    assert data["title"] == "JSON Export Test"
    assert len(data["messages"]) == 1
    assert data["messages"][0]["content"] == "Write a hello world"


@pytest.mark.asyncio
async def test_export_conversation_txt(client, db_session):
    from app.models import Conversation, Message
    from app.utils import new_id

    conv_id = new_id()
    db_session.add(Conversation(id=conv_id, title="TXT Export Test", agent_id="writer", model="qwen3:8b"))
    db_session.add(Message(id=new_id(), conversation_id=conv_id, role="user", content="Write a poem", agent_id="writer"))
    await db_session.commit()

    r = await client.get(f"/api/v1/chat/conversations/{conv_id}/export?format=txt")
    assert r.status_code == 200
    body = r.text
    assert "Phoenix AI" in body
    assert "Write a poem" in body
    assert "You" in body


# ── Conversation list + delete ────────────────────────────────────────

@pytest.mark.asyncio
async def test_delete_conversation(client, db_session):
    from app.models import Conversation, Message
    from app.utils import new_id

    conv_id = new_id()
    db_session.add(Conversation(id=conv_id, title="Delete Me", agent_id="jarvis", model="test"))
    db_session.add(Message(id=new_id(), conversation_id=conv_id, role="user", content="hi", agent_id="jarvis"))
    await db_session.commit()

    # Delete
    r = await client.delete(f"/api/v1/chat/conversations/{conv_id}")
    assert r.status_code == 200

    # Messages should also be gone
    r = await client.get(f"/api/v1/chat/conversations/{conv_id}/messages")
    assert r.json() == []
