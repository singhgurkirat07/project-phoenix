"""
Phoenix AI — Phase 4 Tests
Productivity layer: Projects, Tasks, Notes, Goals API.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base
from app.database import get_db
from app.main import app


# ── Test DB + app override ────────────────────────────────────────────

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


# ── Projects ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_project(client):
    r = await client.post("/api/v1/projects", json={"name": "Phoenix AI", "description": "Portfolio project"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Phoenix AI"
    assert data["status"] == "active"
    assert data["task_count"] == 0
    return data["id"]


@pytest.mark.asyncio
async def test_list_projects_empty(client):
    r = await client.get("/api/v1/projects")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_update_project_status(client):
    create_r = await client.post("/api/v1/projects", json={"name": "Test Project"})
    pid = create_r.json()["id"]
    r = await client.put(f"/api/v1/projects/{pid}", json={"status": "paused"})
    assert r.status_code == 200
    assert r.json()["status"] == "paused"


@pytest.mark.asyncio
async def test_delete_project(client):
    create_r = await client.post("/api/v1/projects", json={"name": "To Delete"})
    pid = create_r.json()["id"]
    r = await client.delete(f"/api/v1/projects/{pid}")
    assert r.status_code == 200
    # Verify gone
    r2 = await client.get(f"/api/v1/projects/{pid}")
    assert r2.status_code == 404


@pytest.mark.asyncio
async def test_project_not_found(client):
    r = await client.get("/api/v1/projects/nonexistent-id")
    assert r.status_code == 404


# ── Tasks ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_task(client):
    r = await client.post("/api/v1/tasks", json={"title": "Build RAG pipeline", "priority": "high"})
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Build RAG pipeline"
    assert data["priority"] == "high"
    assert data["status"] == "todo"


@pytest.mark.asyncio
async def test_task_lifecycle(client):
    # Create
    r = await client.post("/api/v1/tasks", json={"title": "Write tests"})
    tid = r.json()["id"]

    # Update to in_progress
    r = await client.put(f"/api/v1/tasks/{tid}", json={"status": "in_progress"})
    assert r.json()["status"] == "in_progress"

    # Mark done
    r = await client.put(f"/api/v1/tasks/{tid}", json={"status": "done"})
    assert r.json()["status"] == "done"

    # Delete
    r = await client.delete(f"/api/v1/tasks/{tid}")
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_task_filter_by_status(client):
    await client.post("/api/v1/tasks", json={"title": "Task A", "status": "todo"})
    await client.post("/api/v1/tasks", json={"title": "Task B", "status": "done"})
    await client.post("/api/v1/tasks", json={"title": "Task C", "status": "in_progress"})

    r = await client.get("/api/v1/tasks?status=todo")
    tasks = r.json()
    assert all(t["status"] == "todo" for t in tasks)
    assert any(t["title"] == "Task A" for t in tasks)


@pytest.mark.asyncio
async def test_task_filter_by_project(client):
    # Create project and tasks
    proj_r = await client.post("/api/v1/projects", json={"name": "My Project"})
    pid = proj_r.json()["id"]
    await client.post("/api/v1/tasks", json={"title": "Project Task", "project_id": pid})
    await client.post("/api/v1/tasks", json={"title": "Standalone Task"})

    r = await client.get(f"/api/v1/tasks?project_id={pid}")
    tasks = r.json()
    assert all(t["project_id"] == pid for t in tasks)


@pytest.mark.asyncio
async def test_bulk_status_update(client):
    r1 = await client.post("/api/v1/tasks", json={"title": "Bulk Task 1"})
    r2 = await client.post("/api/v1/tasks", json={"title": "Bulk Task 2"})
    ids = [r1.json()["id"], r2.json()["id"]]

    r = await client.post("/api/v1/tasks/bulk-status", json={"ids": ids, "status": "done"})
    assert r.status_code == 200
    assert r.json()["updated"] == 2

    # Verify
    for tid in ids:
        r = await client.get(f"/api/v1/tasks/{tid}")
        assert r.json()["status"] == "done"


# ── Notes ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_note(client):
    r = await client.post("/api/v1/notes", json={
        "title": "My First Note",
        "content": "This is the content of my note.",
        "type": "note",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "My First Note"
    assert data["type"] == "note"


@pytest.mark.asyncio
async def test_create_journal_entry(client):
    r = await client.post("/api/v1/notes", json={
        "content": "Today I built Phase 4 of Phoenix AI.",
        "type": "journal",
    })
    assert r.status_code == 201
    assert r.json()["type"] == "journal"


@pytest.mark.asyncio
async def test_note_search(client):
    await client.post("/api/v1/notes", json={"title": "Python Tips", "content": "Use list comprehensions"})
    await client.post("/api/v1/notes", json={"title": "React Notes", "content": "useState and useEffect"})

    r = await client.get("/api/v1/notes?q=Python")
    notes = r.json()
    assert any("Python" in n["title"] for n in notes)


@pytest.mark.asyncio
async def test_note_type_filter(client):
    await client.post("/api/v1/notes", json={"content": "A note", "type": "note"})
    await client.post("/api/v1/notes", json={"content": "A journal", "type": "journal"})
    await client.post("/api/v1/notes", json={"content": "code = 'snippet'", "type": "snippet"})

    r = await client.get("/api/v1/notes?type=snippet")
    notes = r.json()
    assert all(n["type"] == "snippet" for n in notes)


@pytest.mark.asyncio
async def test_today_journal_upsert(client):
    from datetime import date
    today = date.today().isoformat()

    # Create
    r = await client.post("/api/v1/notes/journal/today", json={
        "content": "Morning entry", "type": "journal"
    })
    assert r.status_code in (200, 201)
    assert r.json()["title"] == today

    # Upsert (update same day)
    r = await client.post("/api/v1/notes/journal/today", json={
        "content": "Updated evening entry", "type": "journal"
    })
    assert r.status_code in (200, 201)
    assert r.json()["content"] == "Updated evening entry"


@pytest.mark.asyncio
async def test_update_note(client):
    r = await client.post("/api/v1/notes", json={"content": "Original", "type": "note"})
    nid = r.json()["id"]
    r = await client.put(f"/api/v1/notes/{nid}", json={"content": "Updated content"})
    assert r.json()["content"] == "Updated content"


# ── Goals ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_goal(client):
    r = await client.post("/api/v1/goals", json={
        "title": "Learn system design",
        "description": "Become proficient in distributed systems",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Learn system design"
    assert data["status"] == "active"
    assert data["progress"] == 0.0


@pytest.mark.asyncio
async def test_update_goal_progress(client):
    r = await client.post("/api/v1/goals", json={"title": "Progress Test Goal"})
    gid = r.json()["id"]

    r = await client.put(f"/api/v1/goals/{gid}", json={"progress": 0.5})
    assert r.json()["progress"] == 0.5

    # Progress clamped to 0-1
    r = await client.put(f"/api/v1/goals/{gid}", json={"progress": 1.5})
    assert r.json()["progress"] == 1.0


@pytest.mark.asyncio
async def test_complete_goal(client):
    r = await client.post("/api/v1/goals", json={"title": "Goal to complete"})
    gid = r.json()["id"]

    r = await client.put(f"/api/v1/goals/{gid}", json={"status": "completed"})
    assert r.json()["status"] == "completed"

    # Active list should not include it
    r = await client.get("/api/v1/goals")
    active_ids = [g["id"] for g in r.json()]
    assert gid not in active_ids


@pytest.mark.asyncio
async def test_list_all_goals(client):
    await client.post("/api/v1/goals", json={"title": "Active goal"})
    r1 = await client.post("/api/v1/goals", json={"title": "Completed goal"})
    gid = r1.json()["id"]
    await client.put(f"/api/v1/goals/{gid}", json={"status": "completed"})

    r = await client.get("/api/v1/goals/all")
    assert len(r.json()) >= 2


@pytest.mark.asyncio
async def test_delete_goal(client):
    r = await client.post("/api/v1/goals", json={"title": "To delete"})
    gid = r.json()["id"]
    r = await client.delete(f"/api/v1/goals/{gid}")
    assert r.status_code == 200
    r2 = await client.get(f"/api/v1/goals/{gid}")
    assert r2.status_code == 404
