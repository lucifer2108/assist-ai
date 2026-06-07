"""
ASSIST OS — Smart Memory Engine: Embeddings (Step 3)
Multi-provider embedding generation.
Priority: nomic-embed-text (Ollama) → HuggingFace API → hash fallback.
"""
import os
import httpx
import hashlib
import math
from typing import Literal

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
HF_API_KEY = os.getenv("HF_API_KEY", "")
HF_EMBED_MODEL = os.getenv("HF_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

EmbedProvider = Literal["ollama", "huggingface", "hash"]


async def embed_ollama(texts: list[str]) -> list[list[float]]:
    """Generates embeddings via nomic-embed-text through Ollama."""
    async with httpx.AsyncClient(timeout=60) as client:
        results = []
        for text in texts:
            r = await client.post(
                f"{OLLAMA_HOST}/api/embeddings",
                json={"model": EMBED_MODEL, "prompt": text},
            )
            r.raise_for_status()
            results.append(r.json()["embedding"])
        return results


async def embed_huggingface(texts: list[str]) -> list[list[float]]:
    """Uses HuggingFace Inference API (free tier) for embeddings."""
    if not HF_API_KEY:
        raise ValueError("HF_API_KEY not set")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"https://api-inference.huggingface.co/pipeline/feature-extraction/{HF_EMBED_MODEL}",
            headers={"Authorization": f"Bearer {HF_API_KEY}"},
            json={"inputs": texts, "options": {"wait_for_model": True}},
        )
        r.raise_for_status()
        return r.json()


def embed_hash_fallback(texts: list[str], dims: int = 384) -> list[list[float]]:
    """
    Deterministic hash-based pseudo-embedding.
    Not suitable for semantic search — emergency fallback only.
    """
    results = []
    for text in texts:
        digest = hashlib.sha256(text.encode()).hexdigest()
        vec = []
        for i in range(dims):
            seed = int(digest[i % 64], 16) / 16.0
            vec.append(math.sin(seed + i) * 0.5)
        results.append(vec)
    return results


async def embed_texts(
    texts: list[str],
    provider: EmbedProvider = "ollama",
) -> list[list[float]]:
    """
    Unified embedding entry point with automatic fallback chain.
    ollama → huggingface → hash_fallback
    """
    try:
        if provider == "ollama":
            return await embed_ollama(texts)
        elif provider == "huggingface":
            return await embed_huggingface(texts)
    except Exception:
        pass

    # Fallback chain
    if provider == "ollama":
        try:
            return await embed_huggingface(texts)
        except Exception:
            pass

    return embed_hash_fallback(texts)
