"""
Phoenix AI — RAG Pipeline
End-to-end orchestration:
  Ingest → Chunk → Embed → Store (ChromaDB + SQLite)
  Query  → Embed → Retrieve → Rerank → Format context
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, AsyncGenerator

from app.config import get_settings
from app.rag.chunker import RecursiveChunker
from app.rag.embedder import get_embeddings, get_single_embedding
from app.rag.ingestor import ingest_file, supported_extensions, IngestError
from app.rag.retriever import KnowledgeRetriever
from app.utils import logger, new_id, utcnow

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

settings = get_settings()

# Batch size for embedding calls (avoids overloading Ollama)
EMBED_BATCH_SIZE = 16


class RAGPipeline:
    """
    Single entry point for all RAG operations.
    One instance per request (holds DB session).
    """

    def __init__(self, db: "AsyncSession"):
        self.db = db
        self.chunker = RecursiveChunker(
            chunk_size=512,
            chunk_overlap=64,
            min_chunk_size=50,
        )
        self.retriever = KnowledgeRetriever(chroma_path=settings.chroma_path)

    # ── Ingestion ─────────────────────────────────────────────────────

    async def ingest(
        self,
        file_path: str,
        doc_id: str,
        doc_name: str,
        tags: list[str] | None = None,
    ) -> AsyncGenerator[dict, None]:
        """
        Full ingestion pipeline with progress streaming.
        Yields status dicts: {"stage": ..., "progress": 0-100, "message": ...}
        Update SQLite status throughout.
        """
        from app.models import KnowledgeDoc
        from sqlalchemy import select

        async def status(stage: str, progress: int, message: str) -> dict:
            return {"stage": stage, "progress": progress, "message": message, "doc_id": doc_id}

        # 1. Mark as processing
        await self._update_doc_status(doc_id, "processing")
        yield await status("extract", 5, "Extracting text from file…")

        try:
            # 2. Extract text
            pages = await ingest_file(file_path)
            total_text = sum(len(p.text) for p in pages)
            logger.info(f"Extracted {len(pages)} pages, {total_text} chars from {doc_name}")
            yield await status("chunk", 20, f"Extracted {len(pages)} page(s). Chunking…")

            # 3. Chunk
            all_chunks = []
            for page in pages:
                chunks = self.chunker.split(page.text, page_num=page.page_num)
                all_chunks.extend(chunks)

            if not all_chunks:
                raise IngestError("No text chunks produced — file may be empty or image-only")

            logger.info(f"Created {len(all_chunks)} chunks from {doc_name}")
            yield await status("embed", 35, f"Created {len(all_chunks)} chunks. Embedding…")

            # 4. Embed in batches
            chunk_texts = [c.text for c in all_chunks]
            all_embeddings: list[list[float]] = []

            for i in range(0, len(chunk_texts), EMBED_BATCH_SIZE):
                batch = chunk_texts[i : i + EMBED_BATCH_SIZE]
                batch_embeddings = await get_embeddings(batch)
                all_embeddings.extend(batch_embeddings)
                progress = 35 + int(50 * (i + len(batch)) / len(chunk_texts))
                yield await status("embed", progress, f"Embedded {i + len(batch)}/{len(chunk_texts)} chunks…")

            yield await status("store", 85, "Storing in vector database…")

            # 5. Store in ChromaDB
            collection = self.retriever._get_collection()
            ids = []
            embeddings = []
            documents = []
            metadatas = []

            for chunk, embedding in zip(all_chunks, all_embeddings):
                chunk_id = f"{doc_id}_{chunk.index}"
                ids.append(chunk_id)
                embeddings.append(embedding)
                documents.append(chunk.text)
                metadatas.append({
                    "doc_id": doc_id,
                    "doc_name": doc_name,
                    **chunk.to_metadata(),
                })

            # Upsert in batches of 100
            for i in range(0, len(ids), 100):
                try:
                    collection.upsert(
                    ids=ids[i:i+100],
                    embeddings=embeddings[i:i+100],
                    documents=documents[i:i+100],
                    metadatas=metadatas[i:i+100],
                    )
                except Exception:
                    import traceback
                    print("UPSERT FAILED")
                    traceback.print_exc()
                    raise

            # 6. Update SQLite
            await self._update_doc_status(doc_id, "ready", chunk_count=len(all_chunks))
            await self.db.commit()

            logger.info(f"RAG ingestion complete: {doc_name} — {len(all_chunks)} chunks stored")
            yield await status("done", 100, f"Ready! {len(all_chunks)} chunks indexed.")

        except IngestError as e:
            await self._update_doc_status(doc_id, "error", error=str(e))
            await self.db.commit()
            yield {"stage": "error", "progress": 0, "message": str(e), "doc_id": doc_id}
        except Exception as e:
            logger.exception(f"RAG ingestion failed for {doc_name}")
            await self._update_doc_status(doc_id, "error", error=str(e))
            await self.db.commit()
            yield {
                "stage": "error",
                "progress": 0,
                "message": f"Ingestion failed: {e}",
                "doc_id": doc_id,
            }
    # ── Query ─────────────────────────────────────────────────────────

    async def query(
        self,
        question: str,
        k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> str:
        """
        Retrieve relevant chunks and format as context string.
        Returns empty string if no relevant chunks found.
        """
        chunks = await self.retriever.retrieve(question, k=k, doc_ids=doc_ids)
        if not chunks:
            return ""
        context = self.retriever.format_context(chunks)
        logger.debug(f"RAG retrieved {len(chunks)} chunks for query: {question[:60]}")
        return context

    async def query_with_sources(
        self,
        question: str,
        k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> tuple[str, list[dict]]:
        """
        Retrieve chunks and return (context_string, sources_list).
        Sources include doc_name, page_num, and relevance score.
        """
        chunks = await self.retriever.retrieve(question, k=k, doc_ids=doc_ids)
        if not chunks:
            return "", []

        context = self.retriever.format_context(chunks)
        sources = [
            {
                "doc_id": c.doc_id,
                "doc_name": c.doc_name,
                "page_num": c.page_num,
                "score": round(c.score, 3),
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ]
        return context, sources

    # ── Document management ───────────────────────────────────────────

    async def delete_document(self, doc_id: str) -> bool:
        """Remove a document from SQLite and all its chunks from ChromaDB."""
        from sqlalchemy import select, delete as sql_delete
        from app.models import KnowledgeDoc

        result = await self.db.execute(
            select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
        )
        doc = result.scalar_one_or_none()
        if not doc:
            return False

        # Delete file from disk
        try:
            Path(doc.file_path).unlink(missing_ok=True)
        except Exception:
            pass

        # Delete from ChromaDB
        deleted = self.retriever.delete_doc_chunks(doc_id)
        logger.info(f"Deleted {deleted} chunks for doc {doc_id}")

        # Delete from SQLite
        await self.db.execute(
            sql_delete(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
        )
        await self.db.commit()
        return True

    async def list_documents(self) -> list[dict]:
        """List all knowledge documents with status and chunk counts."""
        from sqlalchemy import select
        from app.models import KnowledgeDoc

        result = await self.db.execute(
            select(KnowledgeDoc).order_by(KnowledgeDoc.created_at.desc())
        )
        docs = result.scalars().all()
        return [
            {
                "id": d.id,
                "name": d.name,
                "file_type": d.file_type,
                "file_size": d.file_size,
                "chunk_count": d.chunk_count,
                "status": d.status,
                "tags": d.tags or [],
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ]

    # ── Helpers ───────────────────────────────────────────────────────

    async def _update_doc_status(
        self,
        doc_id: str,
        status: str,
        chunk_count: int | None = None,
        error: str | None = None,
    ) -> None:
        from sqlalchemy import select
        from app.models import KnowledgeDoc

        result = await self.db.execute(
            select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id)
        )
        doc = result.scalar_one_or_none()
        if doc:
            doc.status = status
            if chunk_count is not None:
                doc.chunk_count = chunk_count
            await self.db.flush()
