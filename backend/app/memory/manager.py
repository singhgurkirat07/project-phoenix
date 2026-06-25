"""
Phoenix AI — Memory Manager
Unified interface combining short-term, long-term (SQLite), and semantic (ChromaDB) memory.
This is the single entry point for all memory operations across agents.
"""
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from app.utils import logger, new_id, utcnow

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class MemoryManager:
    """
    Three-layer memory system:
      Layer 1 – Short-term : in-session conversation window (handled by chat.py history)
      Layer 2 – Long-term  : SQLite structured facts/goals/preferences
      Layer 3 – Semantic   : ChromaDB vector embeddings for fuzzy recall
    """

    def __init__(self, db: "AsyncSession", chroma_path: str = "./data/chroma"):
        self.db = db
        self._chroma_path = chroma_path
        self._chroma_client = None
        self._collection = None

    # ── ChromaDB lazy init ────────────────────────────────────────────

    def _get_chroma(self):
        if self._chroma_client is None:
            import chromadb
            self._chroma_client = chromadb.PersistentClient(path=self._chroma_path)
            self._collection = self._chroma_client.get_or_create_collection(
                name="phoenix_memories",
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    # ── Long-term memory CRUD ─────────────────────────────────────────

    async def save(
        self,
        content: str,
        memory_type: str = "fact",
        importance: float = 0.5,
        tags: list[str] | None = None,
        source_conversation_id: str | None = None,
    ) -> str:
        """Persist a memory to SQLite + embed in ChromaDB."""
        from sqlalchemy import select
        from app.models import Memory

        # Dedup — skip if very similar memory already exists
        existing = await self.search_semantic_raw(content, k=1)
        if existing and existing[0]["score"] > 0.95:
            logger.debug(f"Memory deduped (too similar): {content[:60]}")
            return existing[0]["id"]

        mem_id = new_id()
        mem = Memory(
            id=mem_id,
            type=memory_type,
            content=content,
            source=source_conversation_id,
            importance=importance,
            tags=tags or [],
        )
        self.db.add(mem)
        await self.db.flush()

        # Async embed + store in ChromaDB
        asyncio.create_task(self._embed_and_store(mem_id, content, memory_type, tags or []))

        logger.debug(f"Memory saved [{memory_type}]: {content[:80]}")
        return mem_id

    async def _embed_and_store(
        self,
        mem_id: str,
        content: str,
        memory_type: str,
        tags: list[str],
    ) -> None:
        """Embed memory content and upsert into ChromaDB."""
        try:
            collection = self._get_chroma()
            # Use simple hash-based embedding as fallback when Ollama unavailable
            embedding = await self._get_embedding(content)
            if embedding:
                collection.upsert(
                    ids=[mem_id],
                    embeddings=[embedding],
                    documents=[content],
                    metadatas=[{"type": memory_type, "tags": ",".join(tags)}],
                )
        except Exception as e:
            logger.warning(f"ChromaDB embed failed (non-fatal): {e}")

    async def _get_embedding(self, text: str) -> list[float] | None:
        """Get embedding via Ollama, fall back to None on failure."""
        try:
            from app.llm.client import get_ollama_client
            client = get_ollama_client()
            if await client.health_check():
                return await client.embed(text)
        except Exception:
            pass
        return None

    async def get_all(
        self,
        memory_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict]:
        """Fetch all memories from SQLite with optional type filter."""
        from sqlalchemy import select
        from app.models import Memory

        q = select(Memory).order_by(Memory.importance.desc(), Memory.created_at.desc())
        if memory_type:
            q = q.where(Memory.type == memory_type)
        q = q.limit(limit).offset(offset)

        result = await self.db.execute(q)
        memories = result.scalars().all()
        return [self._mem_to_dict(m) for m in memories]

    async def get_by_id(self, mem_id: str) -> dict | None:
        from sqlalchemy import select
        from app.models import Memory
        result = await self.db.execute(select(Memory).where(Memory.id == mem_id))
        m = result.scalar_one_or_none()
        return self._mem_to_dict(m) if m else None

    async def update(self, mem_id: str, content: str | None = None, importance: float | None = None) -> bool:
        from sqlalchemy import select
        from app.models import Memory
        result = await self.db.execute(select(Memory).where(Memory.id == mem_id))
        m = result.scalar_one_or_none()
        if not m:
            return False
        if content is not None:
            m.content = content
        if importance is not None:
            m.importance = importance
        m.updated_at = utcnow()
        await self.db.flush()
        return True

    async def delete(self, mem_id: str) -> bool:
        from sqlalchemy import select
        from app.models import Memory
        result = await self.db.execute(select(Memory).where(Memory.id == mem_id))
        m = result.scalar_one_or_none()
        if not m:
            return False
        await self.db.delete(m)
        await self.db.flush()
        # Remove from ChromaDB too
        try:
            collection = self._get_chroma()
            collection.delete(ids=[mem_id])
        except Exception:
            pass
        return True

    # ── Semantic search ───────────────────────────────────────────────

    async def search_semantic_raw(self, query: str, k: int = 5) -> list[dict]:
        """Search ChromaDB for semantically similar memories."""
        try:
            embedding = await self._get_embedding(query)
            if not embedding:
                return []
            collection = self._get_chroma()
            results = collection.query(
                query_embeddings=[embedding],
                n_results=min(k, collection.count() or 1),
            )
            out = []
            for i, doc_id in enumerate(results["ids"][0]):
                out.append({
                    "id": doc_id,
                    "content": results["documents"][0][i],
                    "score": 1 - results["distances"][0][i],  # cosine: distance→similarity
                    "metadata": results["metadatas"][0][i],
                })
            return out
        except Exception as e:
            logger.warning(f"Semantic search failed (non-fatal): {e}")
            return []

    async def search(self, query: str, k: int = 5) -> list[dict]:
        """
        Search memories: semantic if Ollama available, else SQLite LIKE fallback.
        Returns dicts enriched with SQLite metadata.
        """
        semantic_hits = await self.search_semantic_raw(query, k=k)
        if semantic_hits:
            # Enrich with SQLite data
            from sqlalchemy import select
            from app.models import Memory
            ids = [h["id"] for h in semantic_hits]
            result = await self.db.execute(select(Memory).where(Memory.id.in_(ids)))
            db_map = {m.id: m for m in result.scalars().all()}
            enriched = []
            for hit in semantic_hits:
                m = db_map.get(hit["id"])
                if m:
                    d = self._mem_to_dict(m)
                    d["score"] = hit["score"]
                    enriched.append(d)
            return enriched

        # Fallback: simple SQLite LIKE search
        return await self._sqlite_search(query, k)

    async def _sqlite_search(self, query: str, k: int = 5) -> list[dict]:
        from sqlalchemy import select
        from app.models import Memory
        result = await self.db.execute(
            select(Memory)
            .where(Memory.content.ilike(f"%{query}%"))
            .order_by(Memory.importance.desc())
            .limit(k)
        )
        return [self._mem_to_dict(m) for m in result.scalars().all()]

    # ── Context building for agents ───────────────────────────────────

    async def build_context_string(self, query: str, k: int = 6) -> str:
        """
        Build a concise memory context block to inject into agent system prompts.
        Always includes: user profile, active goals + top-k relevant memories.
        """
        lines: list[str] = []

        # 1. User profile
        profile = await self.get_user_profile()
        if profile.get("name"):
            lines.append(f"User name: {profile['name']}")
        if profile.get("preferences"):
            prefs = profile["preferences"]
            if prefs.get("default_agent"):
                lines.append(f"Preferred agent: {prefs['default_agent']}")

        # 2. Active goals
        goals = await self.get_active_goals()
        if goals:
            lines.append(f"Active goals: {'; '.join(g['title'] for g in goals[:3])}")

        # 3. Semantically relevant memories
        relevant = await self.search(query, k=k)
        if relevant:
            lines.append("Relevant context:")
            for mem in relevant:
                prefix = {
                    "fact": "• Know",
                    "preference": "• Prefers",
                    "goal": "• Goal",
                    "event": "• Event",
                }.get(mem["type"], "•")
                lines.append(f"  {prefix}: {mem['content']}")

        return "\n".join(lines) if lines else ""

    # ── Auto-extraction from conversation ────────────────────────────

    async def extract_from_conversation(
        self,
        user_message: str,
        assistant_response: str,
        conversation_id: str,
    ) -> list[str]:
        """
        Use LLM to extract memorable facts from a conversation turn.
        Runs async after the response is sent — never blocks the user.
        """
        try:
            from app.llm.client import get_ollama_client
            from app.llm.router import get_model_for_agent
            client = get_ollama_client()
            if not await client.health_check():
                return []

            prompt = f"""Extract 0-3 memorable facts from this conversation turn.
Only extract facts that are worth remembering long-term (user preferences, goals, personal info, project details).
Skip small talk and generic Q&A.

User: {user_message[:500]}
Assistant: {assistant_response[:500]}

Respond with ONLY a JSON array of strings, e.g.: ["User prefers Python", "User is building Phoenix AI"]
If nothing worth remembering, respond: []"""

            model = get_model_for_agent("jarvis")
            response = await client.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                stream=False,
            )

            # Parse JSON response
            import json, re
            match = re.search(r'\[.*?\]', response, re.DOTALL)
            if not match:
                return []
            facts = json.loads(match.group())
            if not isinstance(facts, list):
                return []

            saved_ids = []
            for fact in facts[:3]:  # Cap at 3 per turn
                if isinstance(fact, str) and len(fact) > 10:
                    mem_id = await self.save(
                        content=fact,
                        memory_type="fact",
                        importance=0.6,
                        source_conversation_id=conversation_id,
                    )
                    saved_ids.append(mem_id)

            if saved_ids:
                logger.info(f"Auto-extracted {len(saved_ids)} memories from conversation")
            return saved_ids

        except Exception as e:
            logger.warning(f"Memory extraction failed (non-fatal): {e}")
            return []

    # ── User profile & goals ─────────────────────────────────────────

    async def get_user_profile(self) -> dict:
        from sqlalchemy import select
        from app.models import UserProfile
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.id == "default")
        )
        profile = result.scalar_one_or_none()
        if not profile:
            return {}
        return {
            "name": profile.name,
            "timezone": profile.timezone,
            "preferences": profile.preferences or {},
        }

    async def upsert_user_profile(self, name: str | None = None, preferences: dict | None = None) -> None:
        from sqlalchemy import select
        from app.models import UserProfile
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.id == "default")
        )
        profile = result.scalar_one_or_none()
        if not profile:
            profile = UserProfile(id="default")
            self.db.add(profile)
        if name is not None:
            profile.name = name
        if preferences is not None:
            existing = profile.preferences or {}
            existing.update(preferences)
            profile.preferences = existing
        await self.db.flush()

    async def get_active_goals(self) -> list[dict]:
        from sqlalchemy import select
        from app.models import Goal
        result = await self.db.execute(
            select(Goal)
            .where(Goal.status == "active")
            .order_by(Goal.created_at.desc())
            .limit(5)
        )
        return [
            {"id": g.id, "title": g.title, "progress": g.progress}
            for g in result.scalars().all()
        ]

    # ── Stats ─────────────────────────────────────────────────────────

    async def get_stats(self) -> dict:
        from sqlalchemy import select, func
        from app.models import Memory, Conversation, Message
        mem_count = (await self.db.execute(select(func.count(Memory.id)))).scalar() or 0
        conv_count = (await self.db.execute(select(func.count(Conversation.id)))).scalar() or 0
        msg_count = (await self.db.execute(select(func.count(Message.id)))).scalar() or 0
        try:
            chroma_count = self._get_chroma().count()
        except Exception:
            chroma_count = 0
        return {
            "memories": mem_count,
            "conversations": conv_count,
            "messages": msg_count,
            "vectors": chroma_count,
        }

    # ── Helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _mem_to_dict(m) -> dict:
        return {
            "id": m.id,
            "type": m.type,
            "content": m.content,
            "source": m.source,
            "importance": m.importance,
            "tags": m.tags or [],
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "updated_at": m.updated_at.isoformat() if m.updated_at else None,
        }
