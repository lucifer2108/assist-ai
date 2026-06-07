"""
ASSIST OS — Smart Memory Engine: Memory Manager (Step 3)
Unified facade: ingest text → chunk → embed → store → retrieve.
Used by Supervisor agent as the single memory interface.
"""
import uuid
from src.memory.chunking import chunk_text, ChunkStrategy
from src.memory.retrieval import search, upsert, list_collections, collection_count


class MemoryManager:
    """
    Central memory interface for all ASSIST OS agents.
    Handles the full pipeline: text → chunks → embeddings → ChromaDB.
    """

    def __init__(self, collection: str = "default"):
        self.collection = collection

    async def remember(
        self,
        text: str,
        source: str = "manual",
        strategy: ChunkStrategy = "paragraph",
        chunk_size: int = 512,
    ) -> dict:
        """
        Ingests raw text into long-term vector memory.
        Automatically chunks, embeds, and stores.
        """
        chunks = chunk_text(text, strategy=strategy, chunk_size=chunk_size)
        if not chunks:
            return {"stored": 0, "collection": self.collection}

        documents = [c["text"] for c in chunks]
        ids = [f"{source}-{uuid.uuid4().hex[:8]}-{c['index']}" for c in chunks]
        metadatas = [
            {
                "source": source,
                "chunk_index": c["index"],
                "strategy": c["strategy"],
                "token_estimate": c["token_estimate"],
            }
            for c in chunks
        ]

        stored = await upsert(self.collection, documents, ids, metadatas)
        return {"stored": stored, "chunks": len(chunks), "collection": self.collection}

    async def recall(self, query: str, top_k: int = 5) -> list[dict]:
        """Retrieves the most relevant memories for a given query."""
        return await search(query, collection=self.collection, top_k=top_k)

    async def recall_as_context(self, query: str, top_k: int = 4) -> str:
        """
        Returns retrieved memories as a formatted context string
        suitable for injection into LLM prompts.
        """
        results = await self.recall(query, top_k=top_k)
        if not results:
            return "No relevant memory found."

        lines = ["[MEMORY CONTEXT]"]
        for i, r in enumerate(results, 1):
            source = r["metadata"].get("source", "unknown")
            lines.append(f"[{i}] (source: {source}, score: {r['score']})")
            lines.append(r["document"])
            lines.append("")
        return "\n".join(lines)

    def stats(self) -> dict:
        return {
            "collection": self.collection,
            "document_count": collection_count(self.collection),
            "all_collections": list_collections(),
        }
