"""
Phoenix AI — Knowledge Base API  (Phase 3)
POST   /api/v1/knowledge/upload          — upload a document
GET    /api/v1/knowledge                 — list all documents
GET    /api/v1/knowledge/{id}            — document details
DELETE /api/v1/knowledge/{id}            — delete document + chunks
POST   /api/v1/knowledge/query           — direct RAG query
GET    /api/v1/knowledge/{id}/status     — SSE ingestion progress
GET    /api/v1/knowledge/supported-types — list supported extensions
"""
import asyncio
import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import KnowledgeDoc
from app.rag import RAGPipeline, supported_extensions
from app.utils import logger, new_id

settings = get_settings()
router = APIRouter(prefix="/knowledge", tags=["knowledge"])

# In-memory progress store: doc_id → list of progress events
# (used to stream status to frontend)
_progress_store: dict[str, list[dict]] = {}


# ── Schemas ───────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    k: int = 5
    doc_ids: list[str] | None = None


# ── Routes ────────────────────────────────────────────────────────────

@router.get("/supported-types")
async def get_supported_types():
    return {"extensions": sorted(supported_extensions())}


@router.post("/upload", status_code=202)
async def upload_document(
    file: UploadFile = File(...),
    tags: str = Form(default=""),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a document and start async ingestion.
    Returns immediately with doc_id; poll /status for progress.
    """
    ext = Path(file.filename or "").suffix.lower()
    if ext not in supported_extensions():
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {ext}. Supported: {sorted(supported_extensions())}",
        )

    # Save file to uploads dir
    doc_id = new_id()
    upload_path = Path(settings.uploads_path) / f"{doc_id}{ext}"
    upload_path.parent.mkdir(parents=True, exist_ok=True)

    content = await file.read()
    upload_path.write_bytes(content)
    logger.info(f"Uploaded: {file.filename} → {upload_path} ({len(content)} bytes)")

    # Create SQLite record
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    doc = KnowledgeDoc(
        id=doc_id,
        name=file.filename or upload_path.name,
        file_path=str(upload_path),
        file_type=ext.lstrip("."),
        file_size=len(content),
        status="pending",
        tags=tag_list,
    )
    db.add(doc)
    await db.commit()

    # Start ingestion as background task
    _progress_store[doc_id] = []
    asyncio.create_task(_run_ingestion(doc_id, str(upload_path), file.filename or upload_path.name, tag_list))

    return {
        "doc_id": doc_id,
        "name": file.filename,
        "status": "processing",
        "message": "Ingestion started. Poll /status for progress.",
    }


async def _run_ingestion(doc_id: str, file_path: str, doc_name: str, tags: list[str]) -> None:
    """Background ingestion task — runs outside request context."""
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        pipeline = RAGPipeline(db)
        async for event in pipeline.ingest(file_path, doc_id, doc_name, tags):
            # Buffer events for SSE
            if doc_id not in _progress_store:
                _progress_store[doc_id] = []
            _progress_store[doc_id].append(event)
            logger.debug(f"Ingest [{doc_id}] {event['stage']} {event['progress']}%")


@router.get("/{doc_id}/status")
async def stream_ingest_status(doc_id: str):
    """
    Server-Sent Events stream for ingestion progress.
    Frontend polls this to update the progress bar.
    """
    async def event_generator():
        seen = 0
        timeout = 180  # max 3 minutes
        elapsed = 0

        while elapsed < timeout:
            events = _progress_store.get(doc_id, [])
            # Send any new events
            while seen < len(events):
                event = events[seen]
                yield f"data: {json.dumps(event)}\n\n"
                seen += 1
                if event.get("stage") in ("done", "error"):
                    # Clean up after a delay
                    await asyncio.sleep(5)
                    _progress_store.pop(doc_id, None)
                    return

            await asyncio.sleep(0.5)
            elapsed += 0.5

        yield f"data: {json.dumps({'stage': 'error', 'message': 'Ingestion timed out', 'progress': 0})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("")
async def list_documents(db: AsyncSession = Depends(get_db)):
    pipeline = RAGPipeline(db)
    return await pipeline.list_documents()


@router.get("/{doc_id}")
async def get_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": doc.id,
        "name": doc.name,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "chunk_count": doc.chunk_count,
        "status": doc.status,
        "tags": doc.tags or [],
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


@router.delete("/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    pipeline = RAGPipeline(db)
    ok = await pipeline.delete_document(doc_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")
    _progress_store.pop(doc_id, None)
    return {"deleted": doc_id}


@router.post("/query")
async def query_knowledge(body: QueryRequest, db: AsyncSession = Depends(get_db)):
    """Direct query against the knowledge base — returns context + sources."""
    pipeline = RAGPipeline(db)
    context, sources = await pipeline.query_with_sources(
        body.question, k=body.k, doc_ids=body.doc_ids
    )
    return {
        "question": body.question,
        "context": context,
        "sources": sources,
        "chunks_found": len(sources),
    }
