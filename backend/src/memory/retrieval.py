"""
ASSIST OS — Smart Memory Engine: Retrieval (Step 3)
Unified vector search interface supporting ChromaDB and Qdrant.
"""
import os
import chromadb
from chromadb.config import Settings
from src.memory.embeddings import embed_texts
from typing import Any

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_data")
_client: chromadb.ClientAPI | None = None


def _chroma() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=CHROMA_PATH,
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def _collection(name: str) -> chromadb.Collection:
    return _chroma().get_or_create_collection(
        name=name, metadata={"hnsw:space": "cosine"}
    )


async def search(
    query: str,
    collection: str = "default",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """
    Semantic similarity search against a ChromaDB collection.
    Returns top_k results sorted by relevance score descending.
    """
    col = _collection(collection)
    embeddings = await embed_texts([query])

    results = col.query(
        query_embeddings=embeddings,
        n_results=min(top_k, col.count() or 1),
    )

    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    ids = results.get("ids", [[]])[0]

    return [
        {
            "id": ids[i],
            "document": docs[i],
            "metadata": metas[i],
            "score": round(1 - dists[i], 4),
        }
        for i in range(len(docs))
    ]


async def upsert(
    collection: str,
    documents: list[str],
    ids: list[str],
    metadatas: list[dict] | None = None,
) -> int:
    col = _collection(collection)
    embeddings = await embed_texts(documents)
    col.upsert(
        documents=documents,
        ids=ids,
        embeddings=embeddings,
        metadatas=metadatas or [{} for _ in documents],
    )
    return len(documents)


def list_collections() -> list[str]:
    return [c.name for c in _chroma().list_collections()]


def collection_count(name: str) -> int:
    return _collection(name).count()


def delete_collection(name: str) -> bool:
    try:
        _chroma().delete_collection(name)
        return True
    except Exception:
        return False
