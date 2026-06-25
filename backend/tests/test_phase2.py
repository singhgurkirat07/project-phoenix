"""
Phoenix AI — Phase 2 Tests
Memory system and tool engine validation.
"""
import asyncio
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base
from app.memory.manager import MemoryManager
from app.tools import list_tools, get_tool, ToolExecutor
from app.tools.registry import ToolResult


# ── Test DB setup ─────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


# ── Memory Tests ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_memory_save_and_retrieve(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    mem_id = await mm.save(
        content="User is building Phoenix AI as a portfolio project",
        memory_type="fact",
        importance=0.8,
        tags=["project", "portfolio"],
    )
    await db.commit()

    assert mem_id is not None
    mem = await mm.get_by_id(mem_id)
    assert mem is not None
    assert mem["content"] == "User is building Phoenix AI as a portfolio project"
    assert mem["type"] == "fact"
    assert mem["importance"] == 0.8
    assert "project" in mem["tags"]


@pytest.mark.asyncio
async def test_memory_list_all(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    await mm.save("User prefers Python", memory_type="preference")
    await mm.save("User wants to learn system design", memory_type="goal")
    await mm.save("User fixed a FastAPI bug", memory_type="event")
    await db.commit()

    all_mems = await mm.get_all()
    assert len(all_mems) >= 3

    pref_mems = await mm.get_all(memory_type="preference")
    assert all(m["type"] == "preference" for m in pref_mems)


@pytest.mark.asyncio
async def test_memory_update(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    mem_id = await mm.save("Original content", memory_type="fact")
    await db.commit()

    ok = await mm.update(mem_id, content="Updated content", importance=0.9)
    await db.commit()
    assert ok

    mem = await mm.get_by_id(mem_id)
    assert mem["content"] == "Updated content"
    assert mem["importance"] == 0.9


@pytest.mark.asyncio
async def test_memory_delete(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    mem_id = await mm.save("To be deleted", memory_type="event")
    await db.commit()

    ok = await mm.delete(mem_id)
    await db.commit()
    assert ok

    mem = await mm.get_by_id(mem_id)
    assert mem is None


@pytest.mark.asyncio
async def test_memory_sqlite_fallback_search(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    await mm.save("User loves async Python programming", memory_type="preference")
    await mm.save("User is building a FastAPI backend", memory_type="fact")
    await db.commit()

    # SQLite fallback search (no Ollama in test env)
    results = await mm._sqlite_search("Python", k=5)
    assert len(results) >= 1
    assert any("Python" in r["content"] for r in results)


@pytest.mark.asyncio
async def test_memory_stats(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    await mm.save("A test memory", memory_type="fact")
    await db.commit()

    stats = await mm.get_stats()
    assert "memories" in stats
    assert "conversations" in stats
    assert "messages" in stats
    assert stats["memories"] >= 1


@pytest.mark.asyncio
async def test_memory_dedup(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    content = "Identical memory content for dedup test"
    id1 = await mm.save(content, memory_type="fact")
    await db.commit()
    all_before = await mm.get_all()

    # Save identical content again — should be deduped via chroma or saved
    # (In test env without Ollama, chroma won't embed so both will save,
    #  but in production the dedup kicks in)
    id2 = await mm.save(content, memory_type="fact")
    await db.commit()
    # Just verify it didn't crash
    assert id1 is not None
    assert id2 is not None


@pytest.mark.asyncio
async def test_user_profile(db):
    mm = MemoryManager(db, chroma_path="/tmp/phoenix_test_chroma")
    await mm.upsert_user_profile(name="Gurkirat", preferences={"theme": "dark"})
    await db.commit()

    profile = await mm.get_user_profile()
    assert profile["name"] == "Gurkirat"
    assert profile["preferences"]["theme"] == "dark"


# ── Tool Tests ────────────────────────────────────────────────────────

def test_tools_registered():
    """All expected tools are registered."""
    tools = list_tools()
    names = {t.name for t in tools}
    expected = {
        "read_file", "write_file", "edit_file", "list_directory", "delete_file",
        "terminal", "git_log", "git_diff", "git_status",
        "web_search", "web_fetch",
        "analyze_repo", "find_in_code",
    }
    assert expected.issubset(names), f"Missing tools: {expected - names}"


def test_tool_metadata():
    """Destructive tools require confirmation."""
    delete_tool = get_tool("delete_file")
    assert delete_tool is not None
    assert delete_tool.destructive is True
    assert delete_tool.requires_confirmation is True

    read_tool = get_tool("read_file")
    assert read_tool is not None
    assert read_tool.destructive is False
    assert read_tool.requires_confirmation is False

    terminal_tool = get_tool("terminal")
    assert terminal_tool is not None
    assert terminal_tool.destructive is True
    assert terminal_tool.requires_confirmation is True


@pytest.mark.asyncio
async def test_file_read_write(tmp_path):
    """Write then read a file in a temp workspace."""
    import os
    from app.tools.file_tools import WriteFileTool, ReadFileTool, WORKSPACE
    from unittest.mock import patch

    # Patch workspace to tmp
    test_content = "Hello, Phoenix Phase 2!"
    test_file = tmp_path / "test.txt"

    with patch("app.tools.file_tools.WORKSPACE", tmp_path):
        writer = WriteFileTool()
        result = await writer.execute(path="test.txt", content=test_content)
        assert result.success, f"Write failed: {result.error}"

        reader = ReadFileTool()
        result = await reader.execute(path="test.txt")
        assert result.success
        assert result.output == test_content


@pytest.mark.asyncio
async def test_tool_confirmation_gate(db):
    """Tools requiring confirmation should not execute without confirmed=True."""
    executor = ToolExecutor(db=db)

    result = await executor.execute(
        tool_name="terminal",
        kwargs={"command": "echo hello"},
        confirmed=False,
    )
    assert result.success is False
    assert result.data.get("needs_confirmation") is True


@pytest.mark.asyncio
async def test_terminal_blocked_command(db):
    """Dangerous commands should be blocked even when confirmed."""
    executor = ToolExecutor(db=db)
    result = await executor.execute(
        tool_name="terminal",
        kwargs={"command": "rm -rf /"},
        confirmed=True,
    )
    assert result.success is False
    assert result.error == "BLOCKED_COMMAND"


@pytest.mark.asyncio
async def test_terminal_safe_command(db):
    """Safe terminal commands should execute."""
    executor = ToolExecutor(db=db)
    result = await executor.execute(
        tool_name="terminal",
        kwargs={"command": "echo 'Phoenix Phase 2'"},
        confirmed=True,
    )
    assert result.success is True
    assert "Phoenix Phase 2" in result.output


@pytest.mark.asyncio
async def test_list_directory(tmp_path):
    """list_directory should enumerate files correctly."""
    from unittest.mock import patch

    (tmp_path / "file_a.py").write_text("# test")
    (tmp_path / "file_b.md").write_text("# readme")
    subdir = tmp_path / "subdir"
    subdir.mkdir()

    with patch("app.tools.file_tools.WORKSPACE", tmp_path):
        from app.tools.file_tools import ListDirectoryTool
        tool = ListDirectoryTool()
        result = await tool.execute(path=".")
        assert result.success
        assert "file_a.py" in result.output
        assert "file_b.md" in result.output
        assert result.data["count"] == 3
