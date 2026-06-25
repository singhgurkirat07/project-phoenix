"""
Phoenix AI — Knowledge Retriever
Queries ChromaDB for relevant chunks, applies MMR reranking for diversity,
and formats results for agent context injection.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.rag.embedder import get_single_embedding
from app.utils import logger


@dataclass
class RetrievedChunk:
    """A chunk returned by retrieval, ready for context injection."""
    doc_id: str
    doc_name: str
    chunk_index: int
    text: str
    score: float          # cosine similarity 0-1
    page_num: int | None
    chunk_id: str         # ChromaDB id


class KnowledgeRetriever:
    """Retrieve relevant knowledge chunks from ChromaDB."""

    def __init__(self, chroma_path: str = "./data/chroma"):
        self._chroma_path = chroma_path
        self._client = None
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            import chromadb
            self._client = chromadb.PersistentClient(path=self._chroma_path)
            self._collection = self._client.get_or_create_collection(
                name="phoenix_knowledge",
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    async def retrieve(
        self,
        query: str,
        k: int = 5,
        doc_ids: list[str] | None = None,   # restrict to specific docs
        use_mmr: bool = True,
        mmr_lambda: float = 0.7,
    ) -> list[RetrievedChunk]:
        """
        Retrieve top-k relevant chunks.
        If use_mmr=True, applies Maximal Marginal Relevance to diversify results.
        """
        try:
            collection = self._get_collection()
            logger.info(f"Collection count: {collection.count()}")

            sample = collection.get(
                limit=5,
                include=["documents", "metadatas"]
            )

            logger.info(f"Sample IDs: {sample.get('ids')}")
            logger.info(f"Sample Docs: {sample.get('documents')}")
            if collection.count() == 0:
                return []

            embedding = await get_single_embedding(query)
            if not embedding:
                logger.warning("Could not embed query — falling back to keyword search")
                return await self._keyword_fallback(query, k, doc_ids)

            # Build where filter
            where = None
            if doc_ids:
                where = {"doc_id": {"$in": doc_ids}}

            # Fetch more candidates for MMR to work with
            n_candidates = min(k * 3, collection.count())
            results = collection.query(
                query_embeddings=[embedding],
                n_results=n_candidates,
                where=where,
                include=["documents", "metadatas", "distances", "embeddings"],
            )

            if not results["ids"] or not results["ids"][0]:
                return []

            candidates = []
            for i, chunk_id in enumerate(results["ids"][0]):
                meta = results["metadatas"][0][i]
                candidates.append(RetrievedChunk(
                    doc_id=meta.get("doc_id", ""),
                    doc_name=meta.get("doc_name", "unknown"),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    text=results["documents"][0][i],
                    score=1.0 - results["distances"][0][i],
                    page_num=int(meta.get("page_num", -1)) or None,
                    chunk_id=chunk_id,
                ))
                # Attach embedding for MMR
                embeddings_result = results.get("embeddings")

                if embeddings_result is not None:
                    candidates[-1]._embedding = embeddings_result[0][i]

            if use_mmr and len(candidates) > k:
                return self._mmr_rerank(candidates, embedding, k, mmr_lambda)
            return candidates[:k]

        except Exception as e:
            logger.warning(f"Retrieval failed (non-fatal): {e}")
            return []

    def _mmr_rerank(
        self,
        candidates: list[RetrievedChunk],
        query_embedding: list[float],
        k: int,
        lam: float,
    ) -> list[RetrievedChunk]:
        """
        Maximal Marginal Relevance — balances relevance and diversity.
        lam=1.0 → pure relevance, lam=0.0 → pure diversity.
        """
        if not candidates:
            return []

        selected: list[RetrievedChunk] = []
        remaining = list(candidates)

        while len(selected) < k and remaining:
            if not selected:
                # First: pick most relevant
                best = max(remaining, key=lambda c: c.score)
            else:
                # MMR score = λ * relevance - (1-λ) * max_similarity_to_selected
                best_score = -float("inf")
                best = remaining[0]
                for candidate in remaining:
                    rel = candidate.score
                    max_sim = max(
                        _cosine_sim(
                            getattr(candidate, "_embedding", []),
                            getattr(s, "_embedding", []),
                        )
                        for s in selected
                    )
                    mmr_score = lam * rel - (1 - lam) * max_sim
                    if mmr_score > best_score:
                        best_score = mmr_score
                        best = candidate

            selected.append(best)
            remaining.remove(best)

        return selected

    async def _keyword_fallback(
        self, query: str, k: int, doc_ids: list[str] | None
    ) -> list[RetrievedChunk]:
        """Simple keyword-based fallback when embeddings fail."""
        try:
            collection = self._get_collection()
            where = {"doc_id": {"$in": doc_ids}} if doc_ids else None
            results = collection.get(where=where, include=["documents", "metadatas"])
            chunks = []
            query_lower = query.lower()
            for i, chunk_id in enumerate(results["ids"]):
                doc = results["documents"][i]
                meta = results["metadatas"][i]
                score = sum(1 for word in query_lower.split() if word in doc.lower()) / max(len(query_lower.split()), 1)
                if score > 0:
                    chunks.append(RetrievedChunk(
                        doc_id=meta.get("doc_id", ""),
                        doc_name=meta.get("doc_name", "unknown"),
                        chunk_index=int(meta.get("chunk_index", 0)),
                        text=doc,
                        score=score,
                        page_num=int(meta.get("page_num", -1)) or None,
                        chunk_id=chunk_id,
                    ))
            return sorted(chunks, key=lambda c: -c.score)[:k]
        except Exception:
            return []

    def format_context(self, chunks: list[RetrievedChunk], max_chars: int = 4000) -> str:
        """Format retrieved chunks into a context string for agent injection."""
        if not chunks:
            return ""

        parts: list[str] = ["## Retrieved Knowledge\n"]
        total = 0

        for chunk in chunks:
            source = chunk.doc_name
            if chunk.page_num:
                source += f", p.{chunk.page_num}"
            header = f"[Source: {source}]"
            block = f"{header}\n{chunk.text}\n"

            if total + len(block) > max_chars:
                break
            parts.append(block)
            total += len(block)

        return "\n".join(parts)

    def delete_doc_chunks(self, doc_id: str) -> int:
        """Delete all chunks for a document. Returns count deleted."""
        try:
            collection = self._get_collection()
            results = collection.get(where={"doc_id": doc_id})
            ids = results["ids"]
            if ids:
                collection.delete(ids=ids)
            return len(ids)
        except Exception as e:
            logger.warning(f"Failed to delete chunks for {doc_id}: {e}")
            return 0

    def count_doc_chunks(self, doc_id: str) -> int:
        """Count chunks stored for a document."""
        try:
            collection = self._get_collection()
            results = collection.get(where={"doc_id": doc_id})
            return len(results["ids"])
        except Exception:
            return 0


def _cosine_sim(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)
