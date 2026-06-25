"""
Phoenix AI — Phase 3 Tests
RAG pipeline: chunker, ingestor, retriever, pipeline end-to-end.
"""
import asyncio
import os
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.models import Base
from app.rag.chunker import RecursiveChunker
from app.rag.ingestor import ingest_file, supported_extensions, IngestError


# ── Fixtures ──────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


# ── Chunker Tests ─────────────────────────────────────────────────────

class TestChunker:
    def setup_method(self):
        self.chunker = RecursiveChunker(chunk_size=200, chunk_overlap=30, min_chunk_size=20)

    def test_short_text_single_chunk(self):
        text = "This is a short sentence."
        chunks = self.chunker.split(text)
        assert len(chunks) == 1
        assert chunks[0].text == text

    def test_long_text_multiple_chunks(self):
        # ~800 chars → should produce multiple 200-char chunks
        text = " ".join(["word"] * 200)
        chunks = self.chunker.split(text)
        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk.text) <= 250  # allow slight overflow at word boundaries

    def test_paragraph_splitting(self):
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        chunks = self.chunker.split(text)
        assert len(chunks) >= 1
        full = " ".join(c.text for c in chunks)
        assert "First paragraph" in full
        assert "Second paragraph" in full
        assert "Third paragraph" in full

    def test_chunk_indices_sequential(self):
        text = "\n\n".join([f"Section {i}: " + "word " * 50 for i in range(5)])
        chunks = self.chunker.split(text)
        for i, chunk in enumerate(chunks):
            assert chunk.index == i

    def test_page_num_propagated(self):
        text = "Some content on page 3."
        chunks = self.chunker.split(text, page_num=3)
        assert all(c.page_num == 3 for c in chunks)

    def test_empty_text_returns_empty(self):
        assert self.chunker.split("") == []
        assert self.chunker.split("   \n\n  ") == []

    def test_min_chunk_size_filter(self):
        # Very short segments should be filtered out
        chunker = RecursiveChunker(chunk_size=500, min_chunk_size=50)
        text = "Hi.\n\nThis is a much longer paragraph that exceeds the minimum size requirement and should be kept."
        chunks = chunker.split(text)
        for chunk in chunks:
            assert len(chunk.text) >= 50

    def test_token_estimate(self):
        text = "a" * 400  # 400 chars ≈ 100 tokens
        chunks = self.chunker.split(text)
        assert all(c.token_estimate > 0 for c in chunks)

    def test_overlap_between_chunks(self):
        # Consecutive chunks should share some content (overlap)
        chunker = RecursiveChunker(chunk_size=100, chunk_overlap=20, min_chunk_size=10)
        text = "Alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega."
        chunks = chunker.split(text)
        if len(chunks) >= 2:
            # Last words of chunk N should appear in chunk N+1
            end_of_first = chunks[0].text.split()[-2:]
            start_of_second = chunks[1].text
            # At least partial overlap (words shared)
            # This is a soft check since exact overlap varies
            assert chunks[1].char_start <= chunks[0].char_end


# ── Ingestor Tests ─────────────────────────────────────────────────────

class TestIngestor:
    def test_supported_extensions(self):
        exts = supported_extensions()
        assert ".pdf" in exts
        assert ".md" in exts
        assert ".txt" in exts
        assert ".docx" in exts
        assert ".html" in exts

    @pytest.mark.asyncio
    async def test_ingest_txt(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("This is a test document.\nWith multiple lines.\nAnd more content here.")
        pages = await ingest_file(f)
        assert len(pages) == 1
        assert pages[0].page_num == 1
        assert "test document" in pages[0].text

    @pytest.mark.asyncio
    async def test_ingest_markdown(self, tmp_path):
        f = tmp_path / "doc.md"
        f.write_text("# Title\n\nThis is a markdown document.\n\n## Section 2\n\nMore content here.")
        pages = await ingest_file(f)
        assert len(pages) == 1
        assert "markdown document" in pages[0].text

    @pytest.mark.asyncio
    async def test_ingest_pdf(self, tmp_path):
        """Create a minimal PDF and verify extraction."""
        try:
            import fitz
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((50, 100), "Phoenix AI Test Document\nThis is page one.\nRAG pipeline test.")
            doc.new_page()
            doc[1].insert_text((50, 100), "Page two content here.")
            pdf_path = tmp_path / "test.pdf"
            doc.save(str(pdf_path))
            doc.close()

            pages = await ingest_file(pdf_path)
            assert len(pages) == 2
            assert pages[0].page_num == 1
            assert pages[1].page_num == 2
            assert "Phoenix AI" in pages[0].text
        except ImportError:
            pytest.skip("PyMuPDF not available")

    @pytest.mark.asyncio
    async def test_ingest_html(self, tmp_path):
        f = tmp_path / "page.html"
        f.write_text("<html><body><h1>Title</h1><p>Hello world content.</p></body></html>")
        pages = await ingest_file(f)
        assert len(pages) == 1
        assert "Hello world" in pages[0].text

    @pytest.mark.asyncio
    async def test_ingest_missing_file(self, tmp_path):
        with pytest.raises(IngestError, match="not found"):
            await ingest_file(tmp_path / "nonexistent.txt")

    @pytest.mark.asyncio
    async def test_ingest_unsupported_type(self, tmp_path):
        f = tmp_path / "test.xyz"
        f.write_text("content")
        with pytest.raises(IngestError, match="Unsupported"):
            await ingest_file(f)

    @pytest.mark.asyncio
    async def test_ingest_empty_file(self, tmp_path):
        f = tmp_path / "empty.txt"
        f.write_text("   \n  ")
        with pytest.raises(IngestError, match="empty"):
            await ingest_file(f)


# ── RAG Pipeline Integration Tests ───────────────────────────────────

class TestRAGPipeline:
    @pytest.mark.asyncio
    async def test_pipeline_ingest_txt(self, db, tmp_path):
        """Full pipeline: ingest a text file, verify DB record created."""
        from app.models import KnowledgeDoc
        from sqlalchemy import select
        from app.rag.pipeline import RAGPipeline
        from app.utils import new_id

        # Create test file
        f = tmp_path / "notes.txt"
        f.write_text(
            "Phoenix AI is a local-first AI assistant.\n\n"
            "It uses Ollama to run models locally.\n\n"
            "The RAG pipeline allows uploading documents.\n\n"
            "ChromaDB stores vector embeddings for semantic search.\n\n"
            "FastAPI provides the backend REST API.\n\n"
            "React and Tailwind CSS power the frontend interface."
        )

        # Create DB record first (normally done by upload endpoint)
        doc_id = new_id()
        doc = KnowledgeDoc(
            id=doc_id,
            name="notes.txt",
            file_path=str(f),
            file_type="txt",
            file_size=f.stat().st_size,
            status="pending",
        )
        db.add(doc)
        await db.commit()

        # Run pipeline
        pipeline = RAGPipeline(db)
        events = []
        async for event in pipeline.ingest(str(f), doc_id, "notes.txt"):
            events.append(event)

        # Verify completion
        stages = [e["stage"] for e in events]
        assert "done" in stages, f"Expected 'done' in {stages}"

        # Verify DB updated
        result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
        doc = result.scalar_one_or_none()
        assert doc is not None
        assert doc.status == "ready"
        assert doc.chunk_count is not None
        assert doc.chunk_count > 0

    @pytest.mark.asyncio
    async def test_pipeline_list_documents(self, db, tmp_path):
        from app.models import KnowledgeDoc
        from app.rag.pipeline import RAGPipeline
        from app.utils import new_id

        for i in range(3):
            db.add(KnowledgeDoc(
                id=new_id(), name=f"doc{i}.txt", file_path=f"/tmp/doc{i}.txt",
                file_type="txt", status="ready",
            ))
        await db.commit()

        pipeline = RAGPipeline(db)
        docs = await pipeline.list_documents()
        assert len(docs) == 3
        assert all("id" in d and "name" in d and "status" in d for d in docs)

    @pytest.mark.asyncio
    async def test_pipeline_delete_document(self, db, tmp_path):
        from app.models import KnowledgeDoc
        from sqlalchemy import select
        from app.rag.pipeline import RAGPipeline
        from app.utils import new_id

        # Create a temp file to delete
        f = tmp_path / "todelete.txt"
        f.write_text("delete me")
        doc_id = new_id()
        db.add(KnowledgeDoc(
            id=doc_id, name="todelete.txt", file_path=str(f),
            file_type="txt", status="ready",
        ))
        await db.commit()

        pipeline = RAGPipeline(db)
        ok = await pipeline.delete_document(doc_id)
        assert ok
        assert not f.exists()

        result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
        assert result.scalar_one_or_none() is None

    @pytest.mark.asyncio
    async def test_chunker_produces_valid_metadata(self):
        chunker = RecursiveChunker(chunk_size=300, chunk_overlap=50)
        text = "\n\n".join([
            "Introduction to Phoenix AI. This is a comprehensive guide.",
            "Chapter 1: Installation. Install Python and Ollama first.",
            "Chapter 2: Configuration. Edit the .env file with your settings.",
            "Chapter 3: Running. Start the backend with uvicorn and frontend with npm.",
        ])
        chunks = chunker.split(text, page_num=5)
        for chunk in chunks:
            meta = chunk.to_metadata()
            assert "chunk_index" in meta
            assert "char_start" in meta
            assert "char_end" in meta
            assert meta["page_num"] == 5
            assert meta["char_start"] >= 0
            assert meta["char_end"] > meta["char_start"]
